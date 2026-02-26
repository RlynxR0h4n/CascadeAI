from datetime import datetime, timezone
from uuid import uuid4

import networkx as nx

from core.cascade_engine import simulate_cascade, apply_mitigation_effect, CascadeResult
from core.models import (
    CascadeResponseModel,
    GraphStateModel,
    NodeModel,
    EdgeModel,
)
from integrations.integration_manager import trigger_sponsor_integrations
from utils.logger import logger, audit_logger


async def execute_full_cascade_protocol(
    base_graph: nx.MultiDiGraph,
    node_id: str,
) -> CascadeResponseModel:
    """
    Complete cascade simulation + integrations pipeline.

    Flow:
      1. Generate incident_id = uuid4()         (FIX 7)
      2. simulate_cascade(base_graph, node_id)   (FIX 1, 3, 4, 9 applied inside)
      3. Freeze metrics (D6 invariant)
      4. If probability > threshold: trigger integrations concurrently (FIX 5)
      5. apply_mitigation_effect(sim_graph)      (FIX 8)
      6. Build final graph state
      7. Return CascadeResponseModel

    GUARANTEES:
      - Always returns valid CascadeResponseModel (integrations have fallbacks)
      - Simulation <200ms (timeout-enforced inside engine)
      - Total response <3s (with integration fallbacks)
      - incident_id traces through every layer
    """
    incident_id = str(uuid4())

    logger.log_cascade_start(node_id, incident_id)

    # Simulation (Fix 1, 3, 4, 9 applied inside simulate_cascade)
    cascade_result = simulate_cascade(base_graph, node_id)

    # METRICS ARE FROZEN HERE — invariant D6
    # cascade_probability reflects predicted collapse BEFORE mitigation.
    # Mitigation affects future state visualization only.
    # Probability is historical risk, not post-intervention stability metric.

    # Integrations (concurrent by default, sequential if STRICT_CRYPTO_CHAIN=True)
    integration_result = await trigger_sponsor_integrations(cascade_result, incident_id)

    # Mitigation (Fix 8) — applied AFTER metrics freeze, AFTER integrations
    mitigation = apply_mitigation_effect(cascade_result.sim_graph, cascade_result.failed_nodes)

    # Build final graph state from mitigated sim_graph
    # GraphStateModel.timestamp originates HERE — never in cascade_engine (D7)
    final_state = _build_graph_state(cascade_result.sim_graph)

    logger.log_cascade_complete(
        origin_node=node_id,
        cascade_depth=cascade_result.cascade_depth,
        cascade_probability=cascade_result.cascade_probability,
        incident_id=incident_id,
    )

    # Phase 7 — Append-only audit trail
    audit_logger.log_incident(incident_id, {
        "origin_node": node_id,
        "cascade_depth": cascade_result.cascade_depth,
        "cascade_probability": cascade_result.cascade_probability,
        "hospitals_affected": cascade_result.hospitals_affected,
        "population_affected": cascade_result.population_affected,
        "mitigation_applied": mitigation.mitigation_applied,
    })

    return CascadeResponseModel(
        incident_id=incident_id,
        origin_node=node_id,
        cascade_log=cascade_result.cascade_log,
        cascade_depth=cascade_result.cascade_depth,
        cascade_probability=cascade_result.cascade_probability,
        time_to_collapse_seconds=cascade_result.time_to_collapse_seconds,
        hospitals_affected=cascade_result.hospitals_affected,
        population_affected=cascade_result.population_affected,
        final_graph_state=final_state,
        mitigation=mitigation,
        datahaven_hash=integration_result.datahaven_hash,
        quai_transaction_hash=integration_result.quai_transaction_hash,
        audio_paths=integration_result.audio_paths,
        integrations_status=integration_result.integrations_status,
    )


def _build_graph_state(sim_graph: nx.MultiDiGraph) -> GraphStateModel:
    """
    Build GraphStateModel from simulation graph snapshot.

    TIMESTAMP DISCIPLINE:
      GraphStateModel.timestamp is created HERE (cascade_service layer).
      It is observability-only — never influences simulation metrics.
      Never originates from cascade_engine. (D7 invariant)
    """
    nodes = []
    for nid in sorted(sim_graph.nodes):  # sorted for deterministic ordering
        data = sim_graph.nodes[nid]
        nodes.append(NodeModel(
            id=nid,
            name=data['name'],
            type=data['type'],
            capacity=data['capacity'],
            current_load=data['current_load'],
            latitude=data['latitude'],
            longitude=data['longitude'],
            population_served=data['population_served'],
            status=data['status'],
        ))

    edges = []
    for u, v, data in sim_graph.edges(data=True):
        edges.append(EdgeModel(
            source=u,
            target=v,
            weight=data.get('weight', 0.0),
            description=data.get('description', ''),
        ))

    total_nodes = sim_graph.number_of_nodes()
    healthy_count = sum(1 for nid in sim_graph.nodes if sim_graph.nodes[nid]['status'] == 'healthy')
    health_percent = (healthy_count / total_nodes * 100) if total_nodes > 0 else 0.0

    return GraphStateModel(
        timestamp=datetime.now(timezone.utc),
        nodes=nodes,
        edges=edges,
        total_nodes=total_nodes,
        total_edges=sim_graph.number_of_edges(),
        system_health_percent=round(health_percent, 2),
    )

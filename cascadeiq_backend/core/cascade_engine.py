import copy
import time
from dataclasses import dataclass, field
from typing import List, Set

import networkx as nx

from config import settings
from core.models import CascadeLogEntryModel, MitigationResultModel
from utils.exceptions import NodeNotFoundException, SimulationTimeoutException

# Constants from config
MAX_WAVES = settings.MAX_CASCADE_WAVES
FAILURE_THRESHOLD = settings.FAILURE_THRESHOLD_MULTIPLIER
TIMEOUT_MS = settings.SIMULATION_TIMEOUT_MS
WEIGHT_DEPTH = settings.CASCADE_WEIGHT_DEPTH
WEIGHT_HOSPITAL = settings.CASCADE_WEIGHT_HOSPITAL
WEIGHT_POPULATION = settings.CASCADE_WEIGHT_POPULATION
MITIGATION_FACTOR = settings.MITIGATION_LOAD_REDUCTION_FACTOR


@dataclass
class CascadeResult:
    """
    Internal result container for cascade simulation.
    Contains NO wall-clock timestamps (D7 invariant).
    Contains NO nondeterministic fields (D1 invariant).
    incident_id is generated OUTSIDE this module (D5 invariant).
    """
    sim_graph: nx.MultiDiGraph
    origin_node: str
    cascade_log: List[CascadeLogEntryModel]
    cascade_depth: int
    cascade_probability: float
    time_to_collapse_seconds: float
    hospitals_affected: int
    population_affected: int
    failed_nodes: Set[str] = field(default_factory=set)


def simulate_cascade(base_graph: nx.MultiDiGraph, origin_node_id: str) -> CascadeResult:
    """
    Execute deterministic cascade simulation.

    FIXES APPLIED:
      FIX 1  — Normalized load redistribution (conservation)
      FIX 3  — copy.deepcopy() not graph.copy()
      FIX 4  — Dynamic probability denominators from graph
      FIX 9  — Timeout enforced inside propagation loop
      FIX 11 — No wall-clock time in results (D7 invariant)

    DETERMINISM CONTRACT:
      - No datetime.utcnow(), time.time(), or random calls
      - time.perf_counter() used ONLY for timeout guard, never stored in results
      - incident_id generated OUTSIDE this function (in cascade_service)
      - Two calls with same origin_node_id produce byte-identical CascadeResult

    Args:
        base_graph: Original graph (NEVER mutated)
        origin_node_id: Node to trigger cascade from

    Returns:
        CascadeResult with all metrics

    Raises:
        NodeNotFoundException: origin_node_id not in graph
        SimulationTimeoutException: exceeded SIMULATION_TIMEOUT_MS
    """

    # ===== PHASE 1: INITIALIZATION =====
    start_time = time.perf_counter()

    if origin_node_id not in base_graph.nodes:
        raise NodeNotFoundException(origin_node_id)

    # IMMUTABILITY ASSERTION — fail fast if base_graph was mutated elsewhere
    assert all(
        base_graph.nodes[n]['status'] == 'healthy'
        for n in base_graph.nodes
    ), "base_graph immutability violated: non-healthy node detected before deepcopy"

    # FIX 3 — DEEP COPY, not shallow copy
    sim_graph = copy.deepcopy(base_graph)

    failed_nodes_set = {origin_node_id}
    newly_failed_this_wave = {origin_node_id}
    cascade_log = []
    current_wave = 0

    sim_graph.nodes[origin_node_id]['status'] = 'failed'

    # ===== PHASE 2: WAVE PROPAGATION =====
    while current_wave < MAX_WAVES:

        # FIX 9 — TIMEOUT ENFORCEMENT INSIDE LOOP
        elapsed_ms = (time.perf_counter() - start_time) * 1000
        if elapsed_ms > TIMEOUT_MS:
            raise SimulationTimeoutException(
                f"Cascade exceeded {TIMEOUT_MS}ms at wave {current_wave}"
            )

        current_wave += 1
        newly_failed = set()

        for failed_node_id in newly_failed_this_wave:
            failed_node_data = sim_graph.nodes[failed_node_id]
            failed_node_load = failed_node_data['current_load']

            # Get outgoing edges (SUPPLIER → DEPENDENT direction)
            successors = sorted(sim_graph.successors(failed_node_id))  # DETERMINISM: sorted

            # FIX 1 — COMPUTE TOTAL OUTGOING WEIGHT FOR NORMALIZATION
            outgoing_edges = []
            total_weight = 0.0
            for dependent_id in successors:
                if dependent_id in failed_nodes_set:
                    continue
                edge_data = sim_graph[failed_node_id][dependent_id][0]
                edge_weight = edge_data['weight']
                outgoing_edges.append((dependent_id, edge_weight))
                total_weight += edge_weight

            # FIX 1 — NORMALIZED PROPORTIONAL REDISTRIBUTION
            if total_weight == 0:
                continue  # No viable dependents to redistribute to

            for dependent_id, edge_weight in outgoing_edges:
                normalized_weight = edge_weight / total_weight
                transferred_load = failed_node_load * normalized_weight
                sim_graph.nodes[dependent_id]['current_load'] += transferred_load

                # Check failure threshold
                capacity = sim_graph.nodes[dependent_id]['capacity']
                if sim_graph.nodes[dependent_id]['current_load'] > FAILURE_THRESHOLD * capacity:
                    newly_failed.add(dependent_id)
                    sim_graph.nodes[dependent_id]['status'] = 'failed'

        # Record wave — FIX 11: no wall-clock time (D7 invariant)
        if newly_failed:
            cascade_log.append(CascadeLogEntryModel(
                wave=current_wave,
                failed_nodes=sorted(list(newly_failed)),
                newly_failed=len(newly_failed)
            ))
            failed_nodes_set.update(newly_failed)
            newly_failed_this_wave = newly_failed
        else:
            break  # Cascade stabilized

    # ===== PHASE 3: METRICS COMPUTATION =====
    cascade_depth = len(cascade_log)

    hospitals_affected = sum(
        1 for nid in failed_nodes_set
        if sim_graph.nodes[nid]['type'] == 'hospital'
    )
    population_affected = sum(
        sim_graph.nodes[nid]['population_served']
        for nid in failed_nodes_set
    )

    # FIX 4 — DYNAMIC DENOMINATORS FROM GRAPH
    total_hospitals = sum(
        1 for nid in sim_graph.nodes
        if sim_graph.nodes[nid]['type'] == 'hospital'
    )
    total_population = sum(
        sim_graph.nodes[nid]['population_served']
        for nid in sim_graph.nodes
    )

    # FIX 4 — CONFIGURABLE WEIGHTS, DYNAMIC NORMALIZATION
    # Guard against division by zero
    depth_component = (cascade_depth / MAX_WAVES) * WEIGHT_DEPTH if MAX_WAVES > 0 else 0
    hospital_component = (hospitals_affected / total_hospitals) * WEIGHT_HOSPITAL if total_hospitals > 0 else 0
    population_component = (population_affected / total_population) * WEIGHT_POPULATION if total_population > 0 else 0

    # FLOAT STABILITY DISCIPLINE: Do NOT refactor the operand order below.
    # Python float addition is not associative. Keeping a fixed left-to-right
    # evaluation order (depth → hospital → population) guarantees identical
    # results across runs and Python minor versions. (D1 invariant)
    cascade_probability = min(100.0, (depth_component + hospital_component + population_component) * 100)

    # D8 — CROSS-ARCHITECTURE FLOAT REPRODUCIBILITY
    # Round AFTER full weighted calculation to eliminate IEEE 754 accumulation
    # drift (±1e-15) across x86/ARM/different CPU microarchitectures.
    # Guarantees byte-identical JSON serialization on any compliant machine.
    # Do NOT round intermediate components. Do NOT change formula ordering.
    cascade_probability = round(cascade_probability, 6)

    time_to_collapse = cascade_depth * 1.5 + 0.5

    # ===== PHASE 4: BUILD RESULT (metrics frozen here) =====
    # D6 invariant: cascade_probability, cascade_depth, hospitals_affected
    # are NEVER modified after this point.
    # D7 invariant: no wall-clock time enters CascadeResult.
    # elapsed_ms is NOT included — if needed for observability,
    # measure it in cascade_service and log via CascadeLogger.

    return CascadeResult(
        sim_graph=sim_graph,
        origin_node=origin_node_id,
        cascade_log=cascade_log,
        cascade_depth=cascade_depth,
        cascade_probability=cascade_probability,
        time_to_collapse_seconds=time_to_collapse,
        hospitals_affected=hospitals_affected,
        population_affected=population_affected,
        failed_nodes=failed_nodes_set,
    )


def apply_mitigation_effect(sim_graph: nx.MultiDiGraph, failed_nodes: set) -> MitigationResultModel:
    """
    FIX 8 — Apply mitigation to simulation graph copy.

    CONSTRAINTS:
      M1: Only modifies sim_graph (deep copy), never base_graph
      M2: Does NOT change cascade_probability or cascade_depth (historical facts)
      M3: Deterministic: same failed set → same mitigation
      M4: Single configurable factor from config
      M5: Only reduces load on SURVIVING overloaded nodes (stress > 1.0)
      M6: Cannot resurrect failed nodes — failed stays failed
      M7: Single-pass, no iterative rebalancing

    Returns:
        MitigationResultModel with stabilization details
    """
    nodes_stabilized = 0

    for nid in sim_graph.nodes:
        node = sim_graph.nodes[nid]
        if node['status'] == 'failed':
            continue  # M6: never resurrect
        if node['current_load'] > node['capacity']:  # M5: only overloaded survivors
            node['current_load'] *= (1 - MITIGATION_FACTOR)
            nodes_stabilized += 1

    return MitigationResultModel(
        mitigation_applied=True,
        mitigation_status="stabilized" if nodes_stabilized > 0 else "none",
        nodes_stabilized=nodes_stabilized,
        load_reduction_factor=MITIGATION_FACTOR,
        megawatts_rerouted=settings.MITIGATION_MEGAWATTS_REROUTED,
    )

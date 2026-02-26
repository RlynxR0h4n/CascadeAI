from pydantic import BaseModel
from typing import List, Dict, Optional, Literal
from datetime import datetime


# ========== Base Models ==========

class NodeModel(BaseModel):
    id: str
    name: str
    type: Literal["power", "water", "hospital", "telecom", "agri", "datacenter"]
    capacity: float                      # MW or normalized (must be > 0)
    current_load: float                  # Current operational load (>= 0)
    latitude: float
    longitude: float
    population_served: int
    status: Literal["healthy", "failed"] = "healthy"


class EdgeModel(BaseModel):
    source: str
    target: str
    weight: float                        # Dependency strength [0, 1]
    description: str = ""


# ========== Cascade Models ==========

class CascadeLogEntryModel(BaseModel):
    wave: int                                    # Wave number (1-indexed) — encodes progression
    failed_nodes: List[str]                      # Node IDs that failed in this wave (sorted)
    newly_failed: int                            # Count of new failures
    # NOTE: No timestamp field. Wave number encodes sequence.
    # Cascade timing is modeled by time_to_collapse_seconds.
    # Real-time timestamps belong in integration payloads and logs,
    # not inside the deterministic simulation path. (FIX 11 — D7)


class GraphStateModel(BaseModel):
    # Generated in cascade_service (observability only).
    # Must never originate from cascade_engine.
    # Must never influence simulation metrics or deterministic outputs.
    timestamp: datetime
    nodes: List[NodeModel]
    edges: List[EdgeModel]
    total_nodes: int
    total_edges: int
    system_health_percent: float


class MitigationResultModel(BaseModel):                 # FIX 8 — NEW
    mitigation_applied: bool
    mitigation_status: str                               # "stabilized" | "none"
    nodes_stabilized: int                                # count of nodes with reduced load
    load_reduction_factor: float                         # config value used
    megawatts_rerouted: float


class IntegrationResultModel(BaseModel):                 # FIX 7 — incident_id added
    incident_id: str                                     # uuid4
    datahaven_hash: str
    quai_transaction_hash: str
    quai_block_number: int
    audio_paths: Dict[str, str]
    integrations_status: Dict[str, str]


class CascadeResponseModel(BaseModel):
    incident_id: str                                     # FIX 7 — uuid4, traceability
    origin_node: str
    cascade_log: List[CascadeLogEntryModel]
    cascade_depth: int
    cascade_probability: float                           # [0, 100]
    time_to_collapse_seconds: float
    hospitals_affected: int
    population_affected: int
    final_graph_state: GraphStateModel
    mitigation: MitigationResultModel                    # FIX 8 — structured mitigation
    datahaven_hash: str
    quai_transaction_hash: str
    audio_paths: Dict[str, str]
    integrations_status: Dict[str, str]


# ========== Adversarial Models ==========

class VulnerabilityNodeModel(BaseModel):
    node_id: str
    node_name: str
    impact_score: float
    population_affected: int
    hospitals_affected: int
    cascade_depth: int
    total_failed_nodes: int


class AdversarialResponseModel(BaseModel):
    top_critical_nodes: List[VulnerabilityNodeModel]
    analysis_timestamp: datetime
    from_cache: bool = False


# ========== Telemetry Models ==========

class TelemetryModel(BaseModel):
    timestamp: datetime
    transformer_temperature: float
    power_load_percent: float
    water_pressure: float
    network_latency_ms: float


# ========== Health Check Models ==========

class IntegrationHealthModel(BaseModel):
    name: str
    status: Literal["ok", "unreachable"]
    fallback_enabled: bool = True


class HealthCheckResponseModel(BaseModel):
    status: str
    timestamp: datetime
    integrations: List[IntegrationHealthModel]
    graph_nodes: int
    graph_edges: int
    graph_validation_ok: bool = True                     # Phase 9 — additive
    uptime_seconds: float = 0.0                          # Phase 9 — additive

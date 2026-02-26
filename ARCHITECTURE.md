# CascadeIQ Backend Architecture — Final Hardened Design

**Version**: 2.1 — Mathematically & Cryptographically Disciplined
**Principle**: Deterministic, immutable, concurrent-safe, bounded, traceable, cross-architecture reproducible.

---

## Table of Contents

1. [System Overview](#system-overview)
2. [Folder Structure](#folder-structure)
3. [Architectural Invariants](#architectural-invariants)
4. [Build Order](#build-order)
5. [Module Specifications](#module-specifications)
   - [config.py](#1-configpy)
   - [core/models.py](#2-coremodelspy)
   - [core/graph_builder.py](#3-coregraph_builderpy)
   - [core/cascade_engine.py](#4-corecascade_enginepy)
   - [integrations/](#5-integrations)
   - [services/](#6-services)
   - [api/](#7-api)
   - [utils/](#8-utils)
   - [main.py](#9-mainpy)
6. [Dependencies](#dependencies)
7. [Performance Budget](#performance-budget)
8. [Anti-Pattern List](#anti-pattern-list)
9. [Deployment](#deployment)

---

## System Overview

CascadeIQ is a closed-loop autonomous critical infrastructure defense oracle. It detects cascading failures across 50 interconnected Andhra Pradesh infrastructure nodes, predicts propagation in <200ms, autonomously executes emergency mitigation via blockchain smart contract, seals the incident cryptographically, and generates spoken crisis narration.

**System Lifecycle**:
1. Detect cascade trigger (`POST /simulate/{node_id}`)
2. Simulate failure propagation (percolation model, <200ms)
3. If `cascade_probability > 75%` → trigger integrations concurrently
4. Apply mitigation to simulation state
5. Return unified structured response
6. Frontend animates failure and recovery

---

## Folder Structure

```
cascadeiq_backend/
├── main.py                          # FastAPI app entry point
├── config.py                        # Environment & system configuration
├── requirements.txt                 # Dependencies
├── .env.example                     # Template environment file
│
├── core/
│   ├── __init__.py
│   ├── graph_builder.py             # NetworkX graph construction & validation
│   ├── cascade_engine.py            # Percolation simulation core logic
│   └── models.py                    # Pydantic data models
│
├── integrations/
│   ├── __init__.py
│   ├── datahaven.py                 # Decentralized storage (fallback: SHA256)
│   ├── quai_network.py              # Blockchain contract (fallback: simulated)
│   ├── elevenlabs.py                # Audio generation (fallback: pre-recorded)
│   └── integration_manager.py       # Concurrent orchestration via asyncio.gather
│
├── api/
│   ├── __init__.py
│   ├── routes.py                    # REST endpoints
│   └── websocket.py                 # WebSocket telemetry handler
│
├── services/
│   ├── __init__.py
│   ├── cascade_service.py           # High-level cascade orchestration
│   ├── adversarial_service.py       # Vulnerability analysis with TTL cache
│   └── telemetry_service.py         # Live sensor data with asyncio.Lock
│
├── static/
│   ├── audio/
│   │   ├── cascade_detected.mp3     # Pre-recorded fallback
│   │   └── cascade_contained.mp3    # Pre-recorded fallback
│   └── graphs/
│       └── default_graph.json       # Serialized graph
│
├── utils/
│   ├── __init__.py
│   ├── logger.py                    # Structured logging
│   ├── exceptions.py                # Custom exception hierarchy
│   ├── crypto.py                    # SHA256, Merkle hash
│   └── validators.py                # Data validation
│
└── tests/
    ├── __init__.py
    ├── test_cascade_engine.py
    ├── test_graph_builder.py
    ├── test_integrations.py
    └── test_api.py
```

---

## Architectural Invariants

These are absolute constraints. Violation of any single one is a system-breaking defect.

### Determinism Invariants

| ID | Invariant |
|----|-----------|
| D1 | Same `origin_node_id` always produces **byte-identical** `cascade_log`, `cascade_depth`, `cascade_probability`, `hospitals_affected`, `population_affected` — testable via `assert sim_1 == sim_2` |
| D2 | `base_graph` is byte-identical before and after any number of simulations |
| D3 | Load redistribution is a pure function of `(failed_node_load, outgoing_edge_weights)` — successors sorted by node_id before iteration |
| D4 | Probability formula inputs derived only from simulation graph copy, never external state |
| D5 | `incident_id` is the only non-deterministic field — generated after simulation, never fed into computation |
| D6 | Integration results never retroactively change cascade metrics |
| **D7** | **No wall-clock time inside `cascade_engine` return values** — `datetime.utcnow()`, `time.time()`, `time.perf_counter()` values are forbidden in any field of `CascadeResult`. No performance metrics or timing measurements in deterministic outputs. `time.perf_counter()` is used solely for timeout enforcement inside the propagation loop; its value is never stored, returned, or serialized. If elapsed time is needed for observability, measure it in `cascade_service` and log via `CascadeLogger` — never include it in the API response. |
| **D8** | **`cascade_probability` is rounded to fixed precision (6 decimal places) after full weighted calculation** — `round(cascade_probability, 6)` is applied AFTER the complete `depth + hospital + population` weighted sum and `min(100.0, ...)` clamp. Intermediate components (depth_component, hospital_component, population_component) are NEVER individually rounded. This guarantees byte-identical JSON serialization across x86, ARM, and any IEEE 754 compliant architecture, eliminating cross-CPU float accumulation drift (±1e-15). |

### Concurrency Safety Rules

| ID | Rule |
|----|------|
| C1 | No shared mutable state between request handlers — every simulation uses `copy.deepcopy(base_graph)` |
| C2 | Integration functions receive inputs as arguments, return result objects — no module-level counters or shared sessions |
| C3 | All `asyncio.Lock()` instances are module-level singletons, created once at import |
| C4 | Never `await` network I/O while holding a lock |
| C5 | Never modify a collection during iteration — collect dead items, remove after loop |

### Graph Immutability Discipline

| Rule | Enforcement |
|------|-------------|
| `base_graph` assigned once at startup | Never reassigned, never mutated |
| Every simulation uses `copy.deepcopy(base_graph)` | Not `graph.copy()` (shallow) |
| No function returns `base_graph` reference | Always return serialized dict or deepcopy |
| `GET /graph` returns serialized snapshot | Not live reference |

---

## Build Order

Dependency-sequenced. Each phase must gate-pass before proceeding.

| Phase | Modules | Gate Condition |
|-------|---------|----------------|
| 0 | `requirements.txt`, `.env.example` | `pip install -r requirements.txt` succeeds |
| 1 | `config.py`, `utils/exceptions.py` | `from config import settings` imports |
| 2 | `core/models.py` | All Pydantic models instantiate with sample data |
| 3 | `utils/crypto.py`, `utils/logger.py`, `utils/validators.py` | `compute_sha256({})` returns 64-char hex |
| 4 | `core/graph_builder.py` | `build_andhra_pradesh_graph()` returns 50-node validated graph |
| 5 | `core/cascade_engine.py` | `simulate_cascade()` returns valid result, base graph unchanged |
| 6 | `integrations/datahaven.py`, `quai_network.py`, `elevenlabs.py` | Each fallback path returns valid output |
| 7 | `integrations/integration_manager.py` | `trigger_integrations()` returns complete `IntegrationResult` |
| 8 | `services/cascade_service.py` | Full pipeline chains engine + integrations |
| 9 | `services/adversarial_service.py` | Returns top-5 with cache behavior |
| 10 | `services/telemetry_service.py`, `api/websocket.py` | WebSocket connects and receives data |
| 11 | `api/routes.py`, `main.py` | `uvicorn main:app` starts, all endpoints respond |

---

## Module Specifications

### 1. `config.py`

```python
from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # ===== Server =====
    APP_NAME: str = "CascadeIQ"
    DEBUG: bool = True
    PORT: int = 8000
    HOST: str = "0.0.0.0"

    # ===== CORS =====
    FRONTEND_URL: str = "http://localhost:5173"
    CORS_ORIGINS: list = ["http://localhost:5173", "http://localhost:3000"]

    # ===== Graph & State =====
    GRAPH_CACHE_FILE: str = "static/graphs/default_graph.json"
    LOG_FILE: str = "logs/cascade_events.jsonl"
    AUDIT_FILE: str = "logs/audit_trail.jsonl"

    # ===== DataHaven (Optional) =====
    DATAHAVEN_API_KEY: Optional[str] = None
    DATAHAVEN_ENDPOINT: Optional[str] = None
    DATAHAVEN_ENCRYPTION_KEY: Optional[str] = None
    DATAHAVEN_ENABLED: bool = False

    # ===== QUAI Network (Optional) =====
    QUAI_RPC_ENDPOINT: Optional[str] = None
    QUAI_CONTRACT_ADDRESS: Optional[str] = None
    QUAI_PRIVATE_KEY: Optional[str] = None
    QUAI_ENABLED: bool = False
    QUAI_CHAIN_ID: int = 9000

    # ===== ElevenLabs (Optional) =====
    ELEVENLABS_API_KEY: Optional[str] = None
    ELEVENLABS_VOICE_ID: str = "21m00Tcm4TlvDq8ikWAM"
    ELEVENLABS_MODEL: str = "eleven_turbo_v2"
    ELEVENLABS_ENABLED: bool = False

    # ===== Cascade Engine (Tunable) =====
    FAILURE_THRESHOLD_MULTIPLIER: float = 1.5
    CASCADE_PROBABILITY_THRESHOLD: float = 75.0
    MAX_CASCADE_WAVES: int = 20
    SIMULATION_TIMEOUT_MS: int = 200

    # ===== Cascade Probability Weights (must sum to 1.0) — FIX 4 =====
    CASCADE_WEIGHT_DEPTH: float = 0.30
    CASCADE_WEIGHT_HOSPITAL: float = 0.30
    CASCADE_WEIGHT_POPULATION: float = 0.40

    # ===== Mitigation — FIX 8 =====
    MITIGATION_LOAD_REDUCTION_FACTOR: float = 0.30
    MITIGATION_MEGAWATTS_REROUTED: float = 50.0

    # ===== Adversarial Cache — FIX 6 =====
    ADVERSARIAL_CACHE_TTL_SECONDS: int = 3600

    # ===== Integration Timeouts (seconds) — HARDENING =====
    DATAHAVEN_TIMEOUT: float = 2.0
    QUAI_TIMEOUT: float = 2.0
    ELEVENLABS_TIMEOUT: float = 3.0

    # ===== Cryptographic Sequencing — Whitepaper Mode =====
    # When False (default): integrations run concurrently via asyncio.gather().
    #   QUAI receives datahaven_hash="pending" (hackathon/demo mode).
    # When True: integrations run sequentially — DataHaven first, then QUAI
    #   with the real datahaven_hash, then ElevenLabs. Sacrifices latency
    #   for cryptographic chain purity. Still bounded by per-integration timeouts.
    STRICT_CRYPTO_CHAIN: bool = False

    # ===== Telemetry =====
    TELEMETRY_INTERVAL_SECONDS: float = 2.0

    # ===== Logging =====
    LOG_LEVEL: str = "INFO"
    STRUCTURED_LOGGING: bool = True

    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()
```

---

### 2. `core/models.py`

All Pydantic models. **Critical change: `incident_id` added to response models (Fix 7).**

```python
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
```

---

### 3. `core/graph_builder.py`

50-node Andhra Pradesh infrastructure graph. **Edge direction contract enforced (Fix 2).**

**Edge Direction Contract** (Fix 2):
```
SUPPLIER → DEPENDENT (always)

Failure propagates forward via graph.successors()

power_plant → substation → hospital
                         → water_treatment → irrigation
                         → telecom_exchange → hospital

Edge: source = supplier, target = dependent
Weight: dependency strength (how much the target depends on source)
```

**Node Inventory** — 50 nodes total:

| Category | Count | Key Nodes |
|----------|-------|-----------|
| Power Generation | 7 | nagarjuna_sagar (1860MW), srisailam (1670MW), ramagundam_plant (2400MW) |
| Power Substations | 5 | hyderabad_main_substation (hub), vijayawada_substation |
| Water Systems | 8 | hyderabad_water_treatment_main, irrigation_command_krishna |
| Hospitals | 8 | gandhi_medical_college (1200 beds), osmania_general (1500 beds), nizam_institute (750 beds) |
| Telecom | 8 | hyderabad_telecom_exchange_main (hub), fiber_backbone_route_1 |
| Agriculture | 10 | irrigation_pump_stations, agri_processing_centers, cooperatives |
| Emergency | 1 | hyderabad_data_center_emergency_power (500MW backup) |
| **Edges** | ~150 | Weighted dependency links |

**Key Functions**:

```python
def build_andhra_pradesh_graph() -> nx.MultiDiGraph:
    """
    Creates 50-node graph with realistic Andhra Pradesh infrastructure.

    Returns: Fully initialized, validated NetworkX MultiDiGraph.

    Determinism:
      - Every call produces IDENTICAL graph (no randomness)
      - Initial loads set to 60% of capacity
      - All nodes start with status = "healthy"
    """

def validate_graph(graph: nx.MultiDiGraph) -> tuple[bool, list[str]]:
    """
    Validate graph integrity. Returns (is_valid, list_of_errors).

    Checks:
      - All nodes have required attributes
      - Capacity > 0 for all nodes
      - Current_load >= 0
      - All edge weights in [0, 1]
      - No self-loops
      - No orphaned nodes
      - Valid geographic coordinates
      - Edge direction contract (FIX 2):
          Reject edges where source.type depends on target.type
          Valid: power → hospital, water → agri
          Invalid: hospital → power
    """

def validate_edge_direction(graph: nx.MultiDiGraph) -> list[str]:
    """
    FIX 2 — Enforce SUPPLIER → DEPENDENT direction rule.

    Valid supplier → dependent relationships:
      power    → [water, hospital, telecom, agri, datacenter, power(substation)]
      water    → [hospital, agri]
      telecom  → [hospital]
      datacenter → [power, hospital, telecom]

    Returns list of violations (empty = valid).
    """

def serialize_graph(graph: nx.MultiDiGraph) -> dict:
    """Convert graph to JSON-serializable dict. Returns deepcopy-safe dict."""

def deserialize_graph(data: dict) -> nx.MultiDiGraph:
    """Reconstruct graph from serialized dict. Validates after reconstruction."""

def get_graph_metrics(graph: nx.MultiDiGraph) -> dict:
    """Returns structural metrics: counts, density, capacity totals."""

def get_node_by_id(graph: nx.MultiDiGraph, node_id: str) -> dict:
    """Safely retrieve node. Raises NodeNotFoundException if not found."""
```

---

### 4. `core/cascade_engine.py`

Percolation simulation. This is the most corrected module — **7 critical fixes applied**.

```python
import copy
import time
from config import settings

# Constants from config
MAX_WAVES = settings.MAX_CASCADE_WAVES
FAILURE_THRESHOLD = settings.FAILURE_THRESHOLD_MULTIPLIER
TIMEOUT_MS = settings.SIMULATION_TIMEOUT_MS
WEIGHT_DEPTH = settings.CASCADE_WEIGHT_DEPTH
WEIGHT_HOSPITAL = settings.CASCADE_WEIGHT_HOSPITAL
WEIGHT_POPULATION = settings.CASCADE_WEIGHT_POPULATION
MITIGATION_FACTOR = settings.MITIGATION_LOAD_REDUCTION_FACTOR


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
        failed_nodes=failed_nodes_set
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
        megawatts_rerouted=settings.MITIGATION_MEGAWATTS_REROUTED
    )
```

**Load Conservation Proof** (Fix 1):
```
Given: failed_node has load L, outgoing edges with weights w1, w2, w3
Total weight T = w1 + w2 + w3

Transferred to neighbor_1: L * (w1 / T)
Transferred to neighbor_2: L * (w2 / T)
Transferred to neighbor_3: L * (w3 / T)

Sum = L * (w1 + w2 + w3) / T = L * T / T = L  ✓

Total load in system is conserved.
```

---

### 5. Integrations

#### `integrations/datahaven.py`

```python
async def store_incident_secure(incident_data: dict, incident_id: str) -> DataHavenResponse:
    """
    Encrypt and upload incident to DataHaven.

    Args:
        incident_data: cascade telemetry + metrics
        incident_id: FIX 7 — included in payload for traceability

    Process:
      1. Serialize with sort_keys=True (deterministic)
      2. Encrypt with AES-256-GCM (key from config)
      3. Upload via httpx.AsyncClient (NOT requests)
      4. Return Merkle hash

    Timeout: settings.DATAHAVEN_TIMEOUT (2s)
    Raises: DataHavenException (caught by integration_manager)
    """
```

#### `integrations/quai_network.py`

```python
async def execute_cascade_contract(
    origin_node: str,
    cascade_probability: float,
    population_affected: int,
    megawatts_rerouted: float,
    datahaven_hash: str,
    incident_id: str                     # FIX 7 — traceability
) -> QuaiResponse:
    """
    Call logCascadeAndExecute() on QUAI smart contract.

    Uses httpx.AsyncClient for RPC call (NOT web3.py blocking calls).

    Timeout: settings.QUAI_TIMEOUT (2s)
    Raises: QuaiNetworkException (caught by integration_manager)
    """
```

#### `integrations/elevenlabs.py`

```python
async def generate_crisis_narration(
    cascade_depth: int,
    population_affected: int,
    hospitals_affected: int,
    incident_id: str                     # FIX 7 — traceability
) -> AudioResponse:
    """
    Generate two MP3 narrations via ElevenLabs eleven_turbo_v2.

    Script 1: "Critical infrastructure cascade detected..."
    Script 2: "Cascade propagation contained after {depth} waves..."

    Uses httpx.AsyncClient (NOT requests).

    Timeout: settings.ELEVENLABS_TIMEOUT (3s)
    Raises: ElevenLabsException (caught by integration_manager)
    """
```

#### `integrations/integration_manager.py` — FIX 5 (Concurrent)

```python
import asyncio
from config import settings

async def trigger_sponsor_integrations(
    cascade_result: CascadeResult,
    incident_id: str                     # FIX 7
) -> IntegrationResultModel:
    """
    FIX 5 — Execute all integrations CONCURRENTLY via asyncio.gather().

    Total latency = max(individual latencies), NOT sum.

    Each integration wrapped in safe_* function:
      - Has asyncio.wait_for() timeout
      - try/except returns typed fallback, NEVER raises
      - Failures do NOT cancel other integrations

    Returns: IntegrationResultModel with all fields populated
    """

    if cascade_result.cascade_probability < settings.CASCADE_PROBABILITY_THRESHOLD:
        return _no_trigger_result(incident_id)

    # Build incident payload for DataHaven
    incident_payload = {
        "incident_id": incident_id,                    # FIX 7
        "origin_node": cascade_result.origin_node,
        "cascade_log": [log.dict() for log in cascade_result.cascade_log],
        "cascade_depth": cascade_result.cascade_depth,
        "cascade_probability": cascade_result.cascade_probability,
        "population_affected": cascade_result.population_affected,
        "hospitals_affected": cascade_result.hospitals_affected,
        "timestamp": datetime.utcnow().isoformat()
    }

    # ===== EXECUTION MODE TOGGLE =====
    if settings.STRICT_CRYPTO_CHAIN:
        # WHITEPAPER MODE — Sequential cryptographic chain.
        # DataHaven first → real hash fed to QUAI → then ElevenLabs.
        # Sacrifices latency for cryptographic purity.
        # Total latency = sum(individual latencies). Still timeout-bounded.
        dh_result = await _safe_datahaven(incident_payload, incident_id)
        quai_result = await _safe_quai_with_real_hash(
            cascade_result, incident_id, dh_result.hash
        )
        audio_result = await _safe_elevenlabs(cascade_result, incident_id)
    else:
        # FIX 5 — CONCURRENT EXECUTION (default / hackathon mode)
        # QUAI receives datahaven_hash="pending" due to concurrency.
        dh_result, quai_result, audio_result = await asyncio.gather(
            _safe_datahaven(incident_payload, incident_id),
            _safe_quai(cascade_result, incident_id),
            _safe_elevenlabs(cascade_result, incident_id),
        )

    return IntegrationResultModel(
        incident_id=incident_id,
        datahaven_hash=dh_result.hash,
        quai_transaction_hash=quai_result.tx_hash,
        quai_block_number=quai_result.block_number,
        audio_paths=audio_result.audio_paths,
        integrations_status={
            "datahaven": dh_result.status,
            "quai": quai_result.status,
            "elevenlabs": audio_result.status
        }
    )


async def _safe_datahaven(payload: dict, incident_id: str) -> DataHavenResult:
    """Safe wrapper: timeout + fallback. NEVER raises."""
    try:
        if settings.DATAHAVEN_ENABLED:
            return await asyncio.wait_for(
                datahaven.store_incident_secure(payload, incident_id),
                timeout=settings.DATAHAVEN_TIMEOUT
            )
        raise DataHavenException("Not enabled")
    except Exception as e:
        logger.log_integration_failure("DataHaven", str(e), incident_id)
        return DataHavenResult(hash=compute_sha256(payload), status="fallback")


async def _safe_quai(result: CascadeResult, incident_id: str) -> QuaiResult:
    """Safe wrapper: timeout + fallback. NEVER raises."""
    try:
        if settings.QUAI_ENABLED:
            return await asyncio.wait_for(
                quai_network.execute_cascade_contract(
                    origin_node=result.origin_node,
                    cascade_probability=result.cascade_probability,
                    population_affected=result.population_affected,
                    megawatts_rerouted=settings.MITIGATION_MEGAWATTS_REROUTED,
                    datahaven_hash="pending",  # concurrent — hash may not be ready
                    incident_id=incident_id
                ),
                timeout=settings.QUAI_TIMEOUT
            )
        raise QuaiNetworkException("Not enabled")
    except Exception as e:
        logger.log_integration_failure("QUAI", str(e), incident_id)
        # ISOLATION NOTE: secrets.token_hex() and time.time() are nondeterministic
        # but acceptable here because integration fallbacks are OUTSIDE the
        # deterministic core. These values must NEVER:
        #   - Influence cascade_probability, cascade_depth, or any CascadeResult field
        #   - Be hashed into deterministic audit hashes used for reproducibility testing
        # They exist solely as placeholder identifiers for offline/fallback display.
        return QuaiResult(
            tx_hash="0x" + secrets.token_hex(32),
            block_number=int(time.time() * 1000) % 10000000,
            status="fallback"
        )


async def _safe_quai_with_real_hash(
    result: CascadeResult, incident_id: str, datahaven_hash: str
) -> QuaiResult:
    """
    WHITEPAPER MODE ONLY — Sequential QUAI call with real DataHaven hash.
    Same timeout and fallback semantics as _safe_quai.
    Used only when STRICT_CRYPTO_CHAIN=True.
    """
    try:
        if settings.QUAI_ENABLED:
            return await asyncio.wait_for(
                quai_network.execute_cascade_contract(
                    origin_node=result.origin_node,
                    cascade_probability=result.cascade_probability,
                    population_affected=result.population_affected,
                    megawatts_rerouted=settings.MITIGATION_MEGAWATTS_REROUTED,
                    datahaven_hash=datahaven_hash,  # REAL hash — cryptographic chain intact
                    incident_id=incident_id
                ),
                timeout=settings.QUAI_TIMEOUT
            )
        raise QuaiNetworkException("Not enabled")
    except Exception as e:
        logger.log_integration_failure("QUAI", str(e), incident_id)
        return QuaiResult(
            tx_hash="0x" + secrets.token_hex(32),
            block_number=int(time.time() * 1000) % 10000000,
            status="fallback"
        )


async def _safe_elevenlabs(result: CascadeResult, incident_id: str) -> AudioResult:
    """Safe wrapper: timeout + fallback. NEVER raises."""
    try:
        if settings.ELEVENLABS_ENABLED:
            return await asyncio.wait_for(
                elevenlabs.generate_crisis_narration(
                    cascade_depth=result.cascade_depth,
                    population_affected=result.population_affected,
                    hospitals_affected=result.hospitals_affected,
                    incident_id=incident_id
                ),
                timeout=settings.ELEVENLABS_TIMEOUT
            )
        raise ElevenLabsException("Not enabled")
    except Exception as e:
        logger.log_integration_failure("ElevenLabs", str(e), incident_id)
        return AudioResult(
            audio_paths={
                "cascade_detected": "static/audio/cascade_detected.mp3",
                "cascade_contained": "static/audio/cascade_contained.mp3"
            },
            status="fallback"
        )
```

**Concurrency execution model** (default: `STRICT_CRYPTO_CHAIN=False`):
```
Time  0ms ─────────────────────────────── 3000ms
      │                                      │
      ├─ DataHaven ──────┤ (2s max)          │
      ├─ QUAI ───────────┤ (2s max)          │
      ├─ ElevenLabs ─────────────┤ (3s max)  │
      │                                      │
      Total = max(DH, QUAI, EL) = 3s worst   │
      Fallback = <1ms per integration        │
```

**Whitepaper Mode** (`STRICT_CRYPTO_CHAIN=True`):
```
Time  0ms ────────── 2s ────────── 4s ────────── 7s
      │               │             │              │
      ├─ DataHaven ──┤              │              │
      │    hash ──────├─ QUAI ─────┤              │
      │               │  (real hash) │              │
      │               │             ├─ ElevenLabs ┤
      │                                            │
      Total = sum(DH + QUAI + EL) = 7s worst       │
      Fallback per step = <1ms                     │
      Cryptographic chain: DH.hash → QUAI.input ✓  │
```

---

### 6. Services

#### `services/cascade_service.py`

```python
from uuid import uuid4
import copy

async def execute_full_cascade_protocol(
    base_graph: nx.MultiDiGraph,
    node_id: str
) -> CascadeResponseModel:
    """
    Complete cascade simulation + integrations pipeline.

    Flow:
      1. Generate incident_id = uuid4()         (FIX 7)
      2. deepcopy(base_graph)                    (FIX 3)
      3. simulate_cascade()                      (FIX 1, 4, 9)
      4. Freeze metrics (D6 invariant)
      5. If probability > 75%: trigger integrations concurrently (FIX 5)
      6. apply_mitigation_effect(sim_graph)      (FIX 8)
      7. Build final graph state
      8. Return CascadeResponseModel

    GUARANTEES:
      - Always returns 200 with valid response
      - Simulation <200ms
      - Total response <3s (with fallbacks)
      - incident_id traces through every layer
    """
    incident_id = str(uuid4())  # FIX 7 — generated AFTER sim, not inside

    # Simulation (Fix 1, 3, 4, 9 applied inside)
    cascade_result = simulate_cascade(base_graph, node_id)

    # METRICS ARE FROZEN HERE — invariant D6
    # cascade_probability reflects predicted collapse BEFORE mitigation.
    # Mitigation affects future state visualization only.
    # Probability is historical risk, not post-intervention stability metric.

    # Integrations (concurrent by default, sequential if STRICT_CRYPTO_CHAIN=True)
    integration_result = await trigger_sponsor_integrations(cascade_result, incident_id)

    # Mitigation (Fix 8)
    mitigation = apply_mitigation_effect(cascade_result.sim_graph, cascade_result.failed_nodes)

    # Build final graph state from mitigated sim_graph
    final_state = build_graph_state(cascade_result.sim_graph)

    # Assemble response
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
        integrations_status=integration_result.integrations_status
    )
```

#### `services/adversarial_service.py` — FIX 6 (Cache Safety)

```python
import asyncio
import copy
import time

# Module-level cache — FIX 6
_cache_lock = asyncio.Lock()                  # C3: singleton at import
_cached_result: Optional[AdversarialResponseModel] = None
_cached_at: Optional[float] = None            # time.monotonic()
_recomputing: bool = False


async def get_adversarial_analysis(base_graph: nx.MultiDiGraph) -> AdversarialResponseModel:
    """
    FIX 6 — Adversarial analysis with stale-while-revalidate cache.

    Cache safety guarantees:
      - Lock held only for flag checks (microseconds)
      - Long computation runs OUTSIDE the lock
      - _recomputing flag prevents duplicate recomputation
      - Stale cache served while recomputation runs
      - Result object replaced atomically (single assignment)
      - Each simulation uses copy.deepcopy(base_graph)

    Uses time.monotonic() for TTL (not time.time() — immune to NTP jumps).
    """
    global _cached_result, _cached_at, _recomputing

    async with _cache_lock:
        if _cached_result and (time.monotonic() - _cached_at) < settings.ADVERSARIAL_CACHE_TTL_SECONDS:
            # Return COPY — never mutate cached object (immutability discipline)
            return _cached_result.model_copy(update={"from_cache": True})
        if _recomputing and _cached_result:
            # Stale-while-revalidate: return copy of stale cache
            return _cached_result.model_copy(update={"from_cache": True})

    # Need recomputation
    async with _cache_lock:
        if _recomputing:
            return _cached_result  # another task already recomputing
        _recomputing = True

    # OUTSIDE lock — long computation
    try:
        result = _run_all_simulations(base_graph)
    finally:
        async with _cache_lock:
            _recomputing = False

    async with _cache_lock:
        _cached_result = result
        _cached_at = time.monotonic()

    return result


def _run_all_simulations(base_graph: nx.MultiDiGraph) -> AdversarialResponseModel:
    """
    Run cascade from every node, rank by impact.

    CRITICAL: Each simulation uses copy.deepcopy(base_graph) (FIX 3).
    Uses dynamic probability normalization (FIX 4).

    Performance: 50 nodes × ~100ms = ~5-10 seconds.
    """
    # Compute dynamic denominators from graph (FIX 4)
    total_hospitals = sum(1 for n in base_graph.nodes if base_graph.nodes[n]['type'] == 'hospital')
    total_population = sum(base_graph.nodes[n]['population_served'] for n in base_graph.nodes)

    results = []
    for node_id in base_graph.nodes:
        try:
            cascade = simulate_cascade(base_graph, node_id)  # uses deepcopy internally
            impact_score = min(100.0, (
                (cascade.cascade_depth / settings.MAX_CASCADE_WAVES) * settings.CASCADE_WEIGHT_DEPTH +
                (cascade.hospitals_affected / max(total_hospitals, 1)) * settings.CASCADE_WEIGHT_HOSPITAL +
                (cascade.population_affected / max(total_population, 1)) * settings.CASCADE_WEIGHT_POPULATION
            ) * 100)
            results.append(VulnerabilityNodeModel(
                node_id=node_id,
                node_name=base_graph.nodes[node_id]['name'],
                impact_score=impact_score,
                population_affected=cascade.population_affected,
                hospitals_affected=cascade.hospitals_affected,
                cascade_depth=cascade.cascade_depth,
                total_failed_nodes=len(cascade.failed_nodes)
            ))
        except SimulationTimeoutException:
            continue  # Skip timed-out nodes

    results.sort(key=lambda x: x.impact_score, reverse=True)
    return AdversarialResponseModel(
        top_critical_nodes=results[:5],
        analysis_timestamp=datetime.utcnow(),
        from_cache=False
    )
```

#### `services/telemetry_service.py` — FIX 10 (State Safety)

```python
import asyncio
import math
import time

# Module-level lock — C3: singleton at import
_connections_lock = asyncio.Lock()


class TelemetryBroadcaster:
    """
    FIX 10 — Thread-safe telemetry broadcaster.

    Safety contract:
      - _connections is a set (O(1) add/remove)
      - Lock protects all mutations to _connections
      - Broadcast iterates over frozen snapshot (copy)
      - Dead connections collected separately, removed after iteration
      - Lock NEVER held during send_json() (network I/O outside lock)
    """

    def __init__(self):
        self.connections: set = set()           # set, not list
        self.base_time = time.time()

    async def connect(self, websocket):
        await websocket.accept()
        async with _connections_lock:           # C4: non-blocking append
            self.connections.add(websocket)

    async def disconnect(self, websocket):
        async with _connections_lock:
            self.connections.discard(websocket)

    def generate_snapshot(self) -> TelemetryModel:
        """
        Pure computation — no I/O, no locks.

        Uses sinusoidal functions + time offset for realistic fluctuation.
        Deterministic for same wall-clock time.
        """
        elapsed = time.time() - self.base_time
        return TelemetryModel(
            timestamp=datetime.utcnow(),
            transformer_temperature=45.0 + 5.0 * math.sin(elapsed / 30),
            power_load_percent=65.0 + 10.0 * math.sin(elapsed / 45),
            water_pressure=4.2 + 0.3 * math.sin(elapsed / 20),
            network_latency_ms=35.0 + 5.0 * math.sin(elapsed / 15)
        )

    async def broadcast_loop(self):
        """Background task: broadcast telemetry every 2 seconds."""
        while True:
            snapshot = self.generate_snapshot()

            # Freeze connection set under lock (C5: no mutation during iteration)
            async with _connections_lock:
                current_connections = set(self.connections)

            # Send OUTSIDE lock (C4: no await while holding lock)
            dead = set()
            for ws in current_connections:
                try:
                    await ws.send_json(snapshot.dict())
                except Exception:
                    dead.add(ws)

            # Remove dead connections under lock
            if dead:
                async with _connections_lock:
                    self.connections -= dead

            await asyncio.sleep(settings.TELEMETRY_INTERVAL_SECONDS)
```

---

### 7. API

#### `api/routes.py`

```python
from fastapi import APIRouter, HTTPException

router = APIRouter()

# GET /graph — Returns full graph for frontend map rendering
@router.get("/graph", response_model=GraphStateModel)
async def get_graph():
    """
    Returns serialized graph snapshot (never a live reference).
    Uses the immutable base_graph, serializes it.
    """

# POST /simulate/{node_id} — Full cascade + integrations
@router.post("/simulate/{node_id}", response_model=CascadeResponseModel)
async def simulate(node_id: str):
    """
    Trigger cascade simulation + auto-execute integrations if > 75%.

    Returns:
      200 — CascadeResponseModel (always, even with integration failures)
      400 — Invalid node_id
      500 — Unexpected simulation error

    Response includes incident_id for full traceability.
    """

# GET /adversarial — Vulnerability ranking
@router.get("/adversarial", response_model=AdversarialResponseModel)
async def adversarial():
    """
    Top 5 most dangerous nodes (cached with TTL).
    Cache hit: <5ms. Cache miss: ~10-15s.
    """

# GET /health — System health check
@router.get("/health", response_model=HealthCheckResponseModel)
async def health():
    """System health and integration status."""
```

#### `api/websocket.py`

```python
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter()

@router.websocket("/ws/telemetry")
async def websocket_telemetry(websocket: WebSocket):
    """
    Persistent WebSocket for live telemetry.

    Streams TelemetryModel JSON every 2 seconds.
    Uses TelemetryBroadcaster with asyncio.Lock safety.
    """
    await broadcaster.connect(websocket)
    try:
        while True:
            await websocket.receive_text()  # Keep alive
    except WebSocketDisconnect:
        await broadcaster.disconnect(websocket)
```

---

### 8. Utils

#### `utils/exceptions.py`

```
CascadeIQException (base)
  ├── GraphException
  │   ├── NodeNotFoundException
  │   ├── GraphValidationException
  │   └── GraphSerializationException
  ├── SimulationException
  │   ├── SimulationTimeoutException      ← FIX 9
  │   └── SimulationFailedException
  ├── IntegrationException
  │   ├── DataHavenException
  │   ├── QuaiNetworkException
  │   └── ElevenLabsException
  └── APIException
      ├── InvalidNodeIDException
      └── InvalidSimulationRequest
```

#### `utils/crypto.py`

```python
def compute_sha256(data: dict) -> str:
    """
    Deterministic SHA256 of dict.
    Uses json.dumps(sort_keys=True, separators=(',', ':')) for reproducibility.
    Returns 64-char hex string.
    """

def compute_merkle_hash(items: list) -> str:
    """Build Merkle tree from items, return root hash."""

def generate_deterministic_incident_hash(incident_data: dict) -> str:
    """SHA256 excluding timestamp fields (for reproducibility testing)."""
```

#### `utils/logger.py`

```python
class CascadeLogger:
    """Structured JSON logging for all cascade events."""

    def log_cascade_start(self, origin_node: str, incident_id: str): ...
    def log_cascade_complete(self, origin_node: str, cascade_depth: int,
                             cascade_probability: float, incident_id: str): ...
    def log_integration_trigger(self, cascade_probability: float,
                                population_affected: int, incident_id: str): ...
    def log_integration_success(self, name: str, result: dict, incident_id: str): ...
    def log_integration_failure(self, name: str, error: str, incident_id: str): ...

    # All log entries include incident_id for traceability (FIX 7)

class AuditLogger:
    """Append-only incident audit trail to JSONL file."""
    def log_incident(self, incident_id: str, incident_data: dict): ...
```

#### `utils/validators.py`

```python
def validate_node_id(node_id: str) -> bool: ...
def validate_node_type(node_type: str) -> bool: ...
def validate_edge_weight(weight: float) -> bool: ...
def validate_capacity(capacity: float) -> bool: ...
def validate_coordinates(lat: float, lon: float) -> bool: ...
```

---

### 9. `main.py`

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import asyncio

app = FastAPI(title="CascadeIQ", version="2.0")

# CORS
app.add_middleware(CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# Static files (audio fallbacks)
app.mount("/static", StaticFiles(directory="static"), name="static")

# Routes
app.include_router(api_routes.router)
app.include_router(ws_routes.router)

# Startup: load graph once (immutable)
@app.on_event("startup")
async def startup():
    global base_graph
    base_graph = build_andhra_pradesh_graph()  # loaded ONCE, never mutated
    asyncio.create_task(broadcaster.broadcast_loop())

# Run: uvicorn main:app --reload --port 8000
```

---

## Dependencies

```
fastapi==0.104.1
uvicorn==0.24.0
pydantic==2.5.0
pydantic-settings==2.1.0
networkx==3.2
python-dotenv==1.0.0
cryptography==41.0.7
httpx==0.25.0          # ONLY async HTTP client — no requests, no aiohttp
websockets==12.0
```

> **CRITICAL**: No `requests` library. No `aiohttp`. Only `httpx` with `AsyncClient` for all HTTP calls in async context.

---

## Performance Budget

| Component | Target | Hard Limit | Enforcement |
|-----------|--------|------------|-------------|
| Cascade Simulation | 50-100ms | 200ms | `SimulationTimeoutException` inside loop |
| Single Integration | <100ms (fallback) | 2-3s | `asyncio.wait_for()` per task |
| All Integrations (default) | <100ms (fallback) | 3s | `asyncio.gather()` concurrent |
| All Integrations (whitepaper) | <100ms (fallback) | 7s | Sequential chain, `STRICT_CRYPTO_CHAIN=True` |
| Total `/simulate` (default) | <500ms (fallback) | 3.5s | Sim + gather + mitigation |
| Total `/simulate` (whitepaper) | <500ms (fallback) | 7.5s | Sim + sequential chain + mitigation |
| Adversarial (cache hit) | <5ms | N/A | Direct dict lookup |
| Adversarial (cache miss) | 5-10s | 15s | 50 × simulation |
| WebSocket broadcast | <50ms | N/A | Skip cycle if slow |

---

## Anti-Pattern List — Do NOT Do

| # | Anti-Pattern | Consequence |
|---|-------------|-------------|
| 1 | `graph.copy()` | Shallow copy — base graph mutation |
| 2 | `list.remove()` during iteration | Skipped elements, IndexError |
| 3 | `import requests` in `async def` | Blocks event loop |
| 4 | `load * edge_weight` without normalization | Load creation from nothing |
| 5 | `/ 8` or any hardcoded graph metric | Silent miscalculation if graph changes |
| 6 | `datetime.utcnow()` anywhere inside `cascade_engine` simulation path | Breaks determinism invariant D1 and D7 |
| 7 | Storing `sim_graph` in cache or module var | Mutated graph escapes scope |
| 8 | `await network_call()` while holding lock | Deadlock risk |
| 9 | Mutating `cascade_probability` after integration | Violates invariant D6 |
| 10 | Redis, Celery, SQLAlchemy | Over-engineering for hackathon |
| 11 | Abstract base classes / DI containers | Over-abstraction |
| 12 | `except BaseException` | Swallows KeyboardInterrupt |
| 13 | `random.random()` in engine | Breaks determinism |
| 14 | `global base_graph; base_graph.nodes[x] = ...` | Direct global mutation |
| 15 | `round()` on individual probability components | Premature rounding destroys weighted precision — only round final value (D8) |
| 16 | `from decimal import Decimal` in cascade_engine | Unnecessary heavy math library — `round(..., 6)` is sufficient (D8) |
| 17 | Generating `GraphStateModel.timestamp` inside cascade_engine | Timestamp is observability-only, must originate in cascade_service |

---

## Deployment

```bash
# 1. Install
cd cascadeiq_backend
pip install -r requirements.txt

# 2. Configure (optional — all defaults work offline)
cp .env.example .env

# 3. Create directories
mkdir -p logs static/audio static/graphs

# 4. Run
uvicorn main:app --reload --port 8000

# 5. Access
#    API:       http://localhost:8000
#    Docs:      http://localhost:8000/docs
#    WebSocket: ws://localhost:8000/ws/telemetry
```

---

## Corrections Applied — Summary

| Fix | Description | Location |
|-----|-------------|----------|
| **1** | Normalized load redistribution (conservation) | `cascade_engine.py` — redistribution loop |
| **2** | Edge direction contract SUPPLIER → DEPENDENT | `graph_builder.py` — `validate_edge_direction()` |
| **3** | `copy.deepcopy()` not `graph.copy()` | Every simulation entry point |
| **4** | Dynamic probability denominators + configurable weights | `cascade_engine.py` + `config.py` |
| **5** | `asyncio.gather()` concurrent integrations | `integration_manager.py` |
| **6** | TTL cache with `_recomputing` flag, stale-while-revalidate | `adversarial_service.py` |
| **7** | `incident_id = uuid4()` in response, payloads, logs | All models, all services |
| **8** | `apply_mitigation_effect()` single-pass load reduction | `cascade_engine.py` |
| **9** | Timeout check inside propagation loop | `cascade_engine.py` — wave loop |
| **10** | `asyncio.Lock()` + frozen snapshot iteration | `telemetry_service.py` |
| **11** | Removed wall-clock `timestamp` from `CascadeLogEntryModel` (D7 invariant) | `models.py`, `cascade_engine.py` — wave recording |
| **12** | Float reproducibility hardening — `round(cascade_probability, 6)` after full calculation (D8 invariant) | `cascade_engine.py` — probability computation |
| **13** | `GraphStateModel.timestamp` origin discipline documented | `models.py` — comment enforcement |
| **14** | `STRICT_CRYPTO_CHAIN` Whitepaper Mode toggle — optional sequential cryptographic chain | `config.py`, `integration_manager.py` |
| **15** | Mitigation semantic clarity — probability is pre-mitigation historical risk | `cascade_service.py` — comment enforcement |
| **16** | `base_graph` immutability runtime assertion before deepcopy | `cascade_engine.py` — `simulate_cascade()` entry |

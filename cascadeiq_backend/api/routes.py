import logging
import time
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

from config import settings
from core.models import (
    AdversarialResponseModel,
    CascadeResponseModel,
    GraphStateModel,
    HealthCheckResponseModel,
    IntegrationHealthModel,
    NodeModel,
    EdgeModel,
)
from services.cascade_service import execute_full_cascade_protocol, _build_graph_state
from services.adversarial_service import get_adversarial_analysis
from utils.exceptions import NodeNotFoundException

logger = logging.getLogger("cascadeiq")

router = APIRouter()


def _get_base_graph():
    """Import base_graph from main module. Avoids circular import at module level."""
    import main
    return main.base_graph


def _get_uptime() -> float:
    """Phase 9 — Get server uptime in seconds from monotonic startup time."""
    import main
    if main.startup_time == 0.0:
        return 0.0
    return round(time.monotonic() - main.startup_time, 2)


@router.get("/graph", response_model=GraphStateModel)
async def get_graph():
    """
    Returns serialized graph snapshot (never a live reference).
    Uses the immutable base_graph, serializes it fresh each call.
    """
    base_graph = _get_base_graph()
    return _build_graph_state(base_graph)


@router.post("/simulate/{node_id}", response_model=CascadeResponseModel)
async def simulate(node_id: str):
    """
    Trigger cascade simulation + auto-execute integrations if > threshold.

    Returns:
      200 — CascadeResponseModel (always, even with integration failures)
      400 — Invalid node_id
      500 — Unexpected simulation error

    Response includes incident_id for full traceability.
    """
    base_graph = _get_base_graph()

    if node_id not in base_graph.nodes:
        raise HTTPException(status_code=400, detail=f"Node '{node_id}' not found in graph")

    try:
        return await execute_full_cascade_protocol(base_graph, node_id)
    except NodeNotFoundException:
        raise HTTPException(status_code=400, detail=f"Node '{node_id}' not found in graph")
    except Exception as e:
        logger.exception("Simulation error")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/adversarial", response_model=AdversarialResponseModel)
async def adversarial():
    """
    Top 5 most dangerous nodes (cached with TTL).
    Cache hit: <5ms. Cache miss: ~5-10s.
    """
    base_graph = _get_base_graph()
    return await get_adversarial_analysis(base_graph)


@router.get("/health", response_model=HealthCheckResponseModel)
async def health():
    """System health and integration status."""
    base_graph = _get_base_graph()

    integrations = [
        IntegrationHealthModel(
            name="DataHaven",
            status="ok" if settings.DATAHAVEN_ENABLED else "unreachable",
            fallback_enabled=True,
        ),
        IntegrationHealthModel(
            name="QUAI Network",
            status="ok" if settings.QUAI_ENABLED else "unreachable",
            fallback_enabled=True,
        ),
        IntegrationHealthModel(
            name="ElevenLabs",
            status="ok" if settings.ELEVENLABS_ENABLED else "unreachable",
            fallback_enabled=True,
        ),
    ]

    return HealthCheckResponseModel(
        status="healthy",
        timestamp=datetime.now(timezone.utc),
        integrations=integrations,
        graph_nodes=base_graph.number_of_nodes(),
        graph_edges=base_graph.number_of_edges(),
        graph_validation_ok=True,              # Phase 9 — graph validated at startup
        uptime_seconds=_get_uptime(),          # Phase 9 — monotonic uptime
    )

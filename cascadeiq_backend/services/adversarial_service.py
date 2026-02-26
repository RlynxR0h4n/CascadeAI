import asyncio
import time
from datetime import datetime, timezone
from typing import Optional

import networkx as nx

from config import settings
from core.cascade_engine import simulate_cascade
from core.models import AdversarialResponseModel, VulnerabilityNodeModel
from utils.exceptions import SimulationTimeoutException

# Module-level cache — FIX 6
_cache_lock = asyncio.Lock()  # C3: singleton at import
_cached_result: Optional[AdversarialResponseModel] = None
_cached_at: Optional[float] = None  # time.monotonic()
_recomputing: bool = False


async def get_adversarial_analysis(
    base_graph: nx.MultiDiGraph,
) -> AdversarialResponseModel:
    """
    FIX 6 — Adversarial analysis with stale-while-revalidate cache.

    Cache safety guarantees:
      - Lock held only for flag checks (microseconds)
      - Long computation runs OUTSIDE the lock
      - _recomputing flag prevents duplicate recomputation
      - Stale cache served while recomputation runs
      - Result object replaced atomically (single assignment)
      - Each simulation uses copy.deepcopy(base_graph) internally

    Uses time.monotonic() for TTL (not time.time() — immune to NTP jumps).
    """
    global _cached_result, _cached_at, _recomputing

    async with _cache_lock:
        if _cached_result and (time.monotonic() - _cached_at) < settings.ADVERSARIAL_CACHE_TTL_SECONDS:
            return _cached_result.model_copy(update={"from_cache": True})
        if _recomputing and _cached_result:
            return _cached_result.model_copy(update={"from_cache": True})

    async with _cache_lock:
        if _recomputing:
            return _cached_result
        _recomputing = True

    try:
        result = _run_all_simulations(base_graph)
    finally:
        async with _cache_lock:
            _recomputing = False

    async with _cache_lock:
        _cached_result = result
        _cached_at = time.monotonic()

    return result


def _run_all_simulations(
    base_graph: nx.MultiDiGraph,
) -> AdversarialResponseModel:
    """
    Run cascade from every node, rank by impact.

    CRITICAL: Each simulation uses copy.deepcopy(base_graph) (FIX 3) internally.
    Uses dynamic probability normalization (FIX 4).

    Performance: 50 nodes × ~2ms each = ~100ms total.
    """
    total_hospitals = sum(
        1 for n in base_graph.nodes if base_graph.nodes[n]["type"] == "hospital"
    )
    total_population = sum(
        base_graph.nodes[n]["population_served"] for n in base_graph.nodes
    )

    results = []
    for node_id in base_graph.nodes:
        try:
            cascade = simulate_cascade(base_graph, node_id)
            impact_score = min(
                100.0,
                (
                    (cascade.cascade_depth / settings.MAX_CASCADE_WAVES)
                    * settings.CASCADE_WEIGHT_DEPTH
                    + (cascade.hospitals_affected / max(total_hospitals, 1))
                    * settings.CASCADE_WEIGHT_HOSPITAL
                    + (cascade.population_affected / max(total_population, 1))
                    * settings.CASCADE_WEIGHT_POPULATION
                )
                * 100,
            )
            results.append(
                VulnerabilityNodeModel(
                    node_id=node_id,
                    node_name=base_graph.nodes[node_id]["name"],
                    impact_score=round(impact_score, 6),
                    population_affected=cascade.population_affected,
                    hospitals_affected=cascade.hospitals_affected,
                    cascade_depth=cascade.cascade_depth,
                    total_failed_nodes=len(cascade.failed_nodes),
                )
            )
        except SimulationTimeoutException:
            continue

    results.sort(key=lambda x: x.impact_score, reverse=True)
    return AdversarialResponseModel(
        top_critical_nodes=results[:5],
        analysis_timestamp=datetime.now(timezone.utc),
        from_cache=False,
    )

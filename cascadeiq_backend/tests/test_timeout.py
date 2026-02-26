"""
Phase 8 — Simulation timeout test.

Verifies:
  - SimulationTimeoutException raised when timeout is exceeded
"""

import pytest

from core.cascade_engine import simulate_cascade
from utils.exceptions import SimulationTimeoutException
from config import settings


def test_timeout_enforcement(base_graph):
    """
    Force an artificially low timeout and verify SimulationTimeoutException is raised.
    """
    import core.cascade_engine as engine

    original_timeout = engine.TIMEOUT_MS

    try:
        # Set timeout to 0ms — any simulation should exceed this
        engine.TIMEOUT_MS = 0

        with pytest.raises(SimulationTimeoutException):
            simulate_cascade(base_graph, next(iter(base_graph.nodes)))
    finally:
        # Restore original timeout
        engine.TIMEOUT_MS = original_timeout

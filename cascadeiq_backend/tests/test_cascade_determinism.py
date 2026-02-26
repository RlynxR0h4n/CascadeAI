"""
Phase 8 — Cascade determinism tests.

Verifies:
  - Same input → identical output (except incident_id)
  - cascade_probability uses round(..., 6)
"""

import pytest

from core.cascade_engine import simulate_cascade


def test_deterministic_output(base_graph):
    """Two simulations on the same node must produce identical results."""
    node_id = next(iter(base_graph.nodes))

    result_a = simulate_cascade(base_graph, node_id)
    result_b = simulate_cascade(base_graph, node_id)

    assert result_a.cascade_depth == result_b.cascade_depth
    assert result_a.cascade_probability == result_b.cascade_probability
    assert result_a.time_to_collapse_seconds == result_b.time_to_collapse_seconds
    assert result_a.hospitals_affected == result_b.hospitals_affected
    assert result_a.population_affected == result_b.population_affected
    assert result_a.failed_nodes == result_b.failed_nodes

    # Cascade log must match wave-by-wave
    assert len(result_a.cascade_log) == len(result_b.cascade_log)
    for log_a, log_b in zip(result_a.cascade_log, result_b.cascade_log):
        assert log_a.wave == log_b.wave
        assert log_a.failed_nodes == log_b.failed_nodes
        assert log_a.newly_failed == log_b.newly_failed


def test_probability_rounding(base_graph):
    """cascade_probability must be rounded to 6 decimal places."""
    node_id = next(iter(base_graph.nodes))
    result = simulate_cascade(base_graph, node_id)

    # round(x, 6) produces at most 6 decimal places
    as_str = f"{result.cascade_probability:.10f}"
    # Everything after the 6th decimal should be zero
    decimal_part = as_str.split(".")[1]
    trailing = decimal_part[6:]
    assert trailing == "0" * len(trailing), (
        f"cascade_probability has more than 6 decimal places: {result.cascade_probability}"
    )

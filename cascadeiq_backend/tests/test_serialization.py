"""
Phase 8 — Graph serialization tests.

Verifies:
  - Round-trip: serialize → deserialize preserves graph structure
  - Canonical fingerprint is stable across calls
"""

import pytest

from core.graph_builder import serialize_graph, deserialize_graph
from utils.graph_serialization import graph_fingerprint


def test_serialize_roundtrip(base_graph):
    """serialize_graph → deserialize_graph must preserve node and edge counts."""
    serialized = serialize_graph(base_graph)
    restored = deserialize_graph(serialized)

    assert restored.number_of_nodes() == base_graph.number_of_nodes()
    assert restored.number_of_edges() == base_graph.number_of_edges()

    # Verify node attributes are preserved
    for node_id in base_graph.nodes:
        assert node_id in restored.nodes
        for key in ("name", "type", "capacity", "status"):
            assert base_graph.nodes[node_id][key] == restored.nodes[node_id][key]


def test_fingerprint_stability(base_graph):
    """Same graph must produce identical SHA256 fingerprint on every call."""
    fp_a = graph_fingerprint(base_graph)
    fp_b = graph_fingerprint(base_graph)

    assert fp_a == fp_b
    assert isinstance(fp_a, str)
    assert len(fp_a) == 64  # SHA256 hex digest length

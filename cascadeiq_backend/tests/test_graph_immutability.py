"""
Phase 8 — Graph immutability test.

Verifies:
  - base_graph is NEVER mutated by simulate_cascade
  - All node statuses remain "healthy" after simulation
"""

from utils.graph_serialization import graph_fingerprint
from core.cascade_engine import simulate_cascade


def test_base_graph_unchanged_after_simulate(base_graph):
    """base_graph must not be mutated by simulate_cascade."""
    fingerprint_before = graph_fingerprint(base_graph)

    # Run simulation on multiple nodes
    nodes_to_test = list(base_graph.nodes)[:5]
    for node_id in nodes_to_test:
        simulate_cascade(base_graph, node_id)

    fingerprint_after = graph_fingerprint(base_graph)

    assert fingerprint_before == fingerprint_after, (
        "base_graph was mutated by simulate_cascade — immutability violation"
    )


def test_all_nodes_healthy_after_simulate(base_graph):
    """All base_graph nodes must remain 'healthy' after simulation."""
    node_id = next(iter(base_graph.nodes))
    simulate_cascade(base_graph, node_id)

    for nid in base_graph.nodes:
        assert base_graph.nodes[nid]["status"] == "healthy", (
            f"Node '{nid}' status is '{base_graph.nodes[nid]['status']}' — expected 'healthy'"
        )

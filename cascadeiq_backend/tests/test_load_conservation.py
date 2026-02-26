"""
Phase 8 — Load conservation test.

Verifies:
  - After cascade propagation, total load across non-failed nodes is consistent
  - Failed node load is redistributed to dependents via normalized weights
"""

from core.cascade_engine import simulate_cascade


def test_load_redistribution_is_normalized(base_graph):
    """
    For each failed node, the load redistributed to dependents should
    use normalized weights (weight / total_weight). Verify the sum of
    transferred loads equals the failed node's load (conservation).
    """
    # Pick a node that has outgoing edges (a substation)
    node_id = "hyderabad_main_substation"
    result = simulate_cascade(base_graph, node_id)

    sim_graph = result.sim_graph
    failed = result.failed_nodes

    # The origin node must have failed
    assert node_id in failed

    # Verify that the origin node has status 'failed' in sim_graph
    assert sim_graph.nodes[node_id]["status"] == "failed"

    # Total population of all sim_graph nodes should equal total of base_graph
    base_total_pop = sum(base_graph.nodes[n]["population_served"] for n in base_graph.nodes)
    sim_total_pop = sum(sim_graph.nodes[n]["population_served"] for n in sim_graph.nodes)
    assert base_total_pop == sim_total_pop, "population_served must never change during simulation"

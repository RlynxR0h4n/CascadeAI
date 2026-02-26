"""
Deterministic graph serialization/deserialization utilities.

Requirements:
  - Nodes sorted by node_id
  - Edges sorted by (source, target)
  - Full precision floats preserved
  - No raw NetworkX objects returned to API
"""

import networkx as nx

from utils.exceptions import GraphSerializationException, GraphValidationException


def serialize_graph(graph: nx.MultiDiGraph) -> dict:
    """
    Convert graph to JSON-serializable dict with deterministic ordering.

    Nodes: sorted by node_id.
    Edges: sorted by (source, target).
    Full float precision preserved (no rounding).
    """
    nodes = []
    for node_id in sorted(graph.nodes):
        node_data = dict(graph.nodes[node_id])
        node_data["id"] = node_id
        nodes.append(node_data)

    edges = []
    for u, v, data in graph.edges(data=True):
        edge = {"source": u, "target": v, **data}
        edges.append(edge)

    # Sort edges deterministically by (source, target)
    edges.sort(key=lambda e: (e["source"], e["target"]))

    return {
        "nodes": nodes,
        "edges": edges,
        "total_nodes": graph.number_of_nodes(),
        "total_edges": graph.number_of_edges(),
    }


def deserialize_graph(data: dict) -> nx.MultiDiGraph:
    """
    Reconstruct graph from serialized dict.

    Raises GraphSerializationException on structural errors.
    Does NOT validate business rules (use graph_validator for that).
    """
    try:
        G = nx.MultiDiGraph()

        for node in data["nodes"]:
            node_copy = dict(node)
            node_id = node_copy.pop("id")
            G.add_node(node_id, **node_copy)

        for edge in data["edges"]:
            edge_copy = dict(edge)
            source = edge_copy.pop("source")
            target = edge_copy.pop("target")
            G.add_edge(source, target, **edge_copy)

        return G
    except (KeyError, TypeError) as e:
        raise GraphSerializationException(f"Failed to deserialize graph: {e}")

"""
Standalone graph validation module.

Called once at application startup after graph build.
NEVER mutates the graph.
Raises GraphValidationException on any rule violation.
"""

import networkx as nx

from utils.exceptions import GraphValidationException


VALID_NODE_STATUSES = {"healthy", "failed"}
VALID_NODE_TYPES = {"power", "water", "hospital", "telecom", "agri", "datacenter"}
MIN_NODES = 40
LAT_MIN, LAT_MAX = 10.0, 25.0
LON_MIN, LON_MAX = 70.0, 90.0


def validate_graph(graph: nx.MultiDiGraph) -> None:
    """
    Comprehensive graph validation. Raises on first batch of errors.

    Rules enforced:
      - Each node: capacity > 0, current_load >= 0, status in {healthy, failed}
      - Each node: latitude [10, 25], longitude [70, 90] (Andhra Pradesh bounds)
      - Each edge: weight in [0, 1], source != target
      - No orphan nodes (every node has in_degree or out_degree > 0)
      - Graph must contain at least MIN_NODES nodes

    Does NOT mutate graph.
    """
    errors = []

    # Minimum node count
    if graph.number_of_nodes() < MIN_NODES:
        errors.append(
            f"Graph has {graph.number_of_nodes()} nodes, minimum required is {MIN_NODES}"
        )

    # Node validation
    for node_id in graph.nodes:
        data = graph.nodes[node_id]

        # capacity > 0
        capacity = data.get("capacity", 0)
        if capacity <= 0:
            errors.append(f"Node '{node_id}': capacity must be > 0, got {capacity}")

        # current_load >= 0
        load = data.get("current_load", -1)
        if load < 0:
            errors.append(f"Node '{node_id}': current_load must be >= 0, got {load}")

        # status
        status = data.get("status", "")
        if status not in VALID_NODE_STATUSES:
            errors.append(
                f"Node '{node_id}': status must be in {VALID_NODE_STATUSES}, got '{status}'"
            )

        # type
        node_type = data.get("type", "")
        if node_type not in VALID_NODE_TYPES:
            errors.append(
                f"Node '{node_id}': type must be in {VALID_NODE_TYPES}, got '{node_type}'"
            )

        # latitude bounds
        lat = data.get("latitude", 0)
        if not (LAT_MIN <= lat <= LAT_MAX):
            errors.append(
                f"Node '{node_id}': latitude must be [{LAT_MIN}, {LAT_MAX}], got {lat}"
            )

        # longitude bounds
        lon = data.get("longitude", 0)
        if not (LON_MIN <= lon <= LON_MAX):
            errors.append(
                f"Node '{node_id}': longitude must be [{LON_MIN}, {LON_MAX}], got {lon}"
            )

    # Edge validation
    for u, v, data in graph.edges(data=True):
        # source != target
        if u == v:
            errors.append(f"Edge self-loop: '{u}' -> '{v}'")

        # weight in [0, 1]
        weight = data.get("weight", -1)
        if not (0.0 <= weight <= 1.0):
            errors.append(f"Edge '{u}' -> '{v}': weight must be [0, 1], got {weight}")

    # No orphan nodes
    for node_id in graph.nodes:
        if graph.degree(node_id) == 0:
            errors.append(f"Orphan node (zero degree): '{node_id}'")

    if errors:
        raise GraphValidationException(errors)

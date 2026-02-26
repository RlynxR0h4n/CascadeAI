VALID_NODE_TYPES = {"power", "water", "hospital", "telecom", "agri", "datacenter"}


def validate_node_id(node_id: str) -> bool:
    """Validate that a node ID is a non-empty string."""
    return isinstance(node_id, str) and len(node_id.strip()) > 0


def validate_node_type(node_type: str) -> bool:
    """Validate that a node type is one of the allowed types."""
    return node_type in VALID_NODE_TYPES


def validate_edge_weight(weight: float) -> bool:
    """Validate that an edge weight is in [0, 1]."""
    return isinstance(weight, (int, float)) and 0.0 <= weight <= 1.0


def validate_capacity(capacity: float) -> bool:
    """Validate that capacity is positive."""
    return isinstance(capacity, (int, float)) and capacity > 0


def validate_coordinates(lat: float, lon: float) -> bool:
    """Validate that coordinates are within valid geographic bounds."""
    return (
        isinstance(lat, (int, float))
        and isinstance(lon, (int, float))
        and -90.0 <= lat <= 90.0
        and -180.0 <= lon <= 180.0
    )

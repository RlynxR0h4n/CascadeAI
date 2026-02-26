# CascadeIQ — Custom Exception Hierarchy
# Every exception inherits from CascadeIQException for unified handling.


class CascadeIQException(Exception):
    """Base exception for all CascadeIQ errors."""
    pass


# ========== Graph Exceptions ==========

class GraphException(CascadeIQException):
    """Base exception for graph-related errors."""
    pass


class NodeNotFoundException(GraphException):
    """Raised when a node_id is not found in the graph."""

    def __init__(self, node_id: str):
        self.node_id = node_id
        super().__init__(f"Node not found: {node_id}")


class GraphValidationException(GraphException):
    """Raised when graph validation fails."""

    def __init__(self, errors: list):
        self.errors = errors
        super().__init__(f"Graph validation failed with {len(errors)} error(s): {errors}")


class GraphSerializationException(GraphException):
    """Raised when graph serialization or deserialization fails."""
    pass


# ========== Simulation Exceptions ==========

class SimulationException(CascadeIQException):
    """Base exception for simulation-related errors."""
    pass


class SimulationTimeoutException(SimulationException):
    """Raised when cascade simulation exceeds SIMULATION_TIMEOUT_MS."""
    pass


class SimulationFailedException(SimulationException):
    """Raised when simulation encounters an unexpected internal error."""
    pass


# ========== Integration Exceptions ==========

class IntegrationException(CascadeIQException):
    """Base exception for integration-related errors."""
    pass


class DataHavenException(IntegrationException):
    """Raised when DataHaven integration fails."""
    pass


class QuaiNetworkException(IntegrationException):
    """Raised when QUAI Network integration fails."""
    pass


class ElevenLabsException(IntegrationException):
    """Raised when ElevenLabs integration fails."""
    pass


class IntegrationTimeoutException(IntegrationException):
    """Raised when an integration call exceeds its configured timeout."""
    pass


# ========== API Exceptions ==========

class APIException(CascadeIQException):
    """Base exception for API-related errors."""
    pass


class InvalidNodeIDException(APIException):
    """Raised when an invalid node_id is provided to an endpoint."""

    def __init__(self, node_id: str):
        self.node_id = node_id
        super().__init__(f"Invalid node ID: {node_id}")


class InvalidSimulationRequest(APIException):
    """Raised when a simulation request is malformed."""
    pass

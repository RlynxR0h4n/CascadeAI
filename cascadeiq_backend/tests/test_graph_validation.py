"""
Phase 8 — Graph validation tests.

Verifies:
  - Built graph passes validation
  - Tampered graph raises GraphValidationException
"""

import copy

import pytest

from core.graph_validator import validate_graph
from utils.exceptions import GraphValidationException


def test_built_graph_passes_validation(base_graph):
    """The standard Andhra Pradesh graph must pass all validation rules."""
    # Should not raise
    validate_graph(base_graph)


def test_negative_capacity_fails_validation(base_graph):
    """A graph with negative capacity must raise GraphValidationException."""
    tampered = copy.deepcopy(base_graph)
    # Pick the first node and set capacity to -1
    first_node = next(iter(tampered.nodes))
    tampered.nodes[first_node]["capacity"] = -1

    with pytest.raises(GraphValidationException):
        validate_graph(tampered)

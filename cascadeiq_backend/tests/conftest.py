"""
Shared pytest fixtures for CascadeIQ test suite.
"""

import sys
import os

import pytest

# Ensure cascadeiq_backend is on sys.path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


@pytest.fixture(scope="session")
def base_graph():
    """Build the Andhra Pradesh graph once per test session."""
    from core.graph_builder import build_andhra_pradesh_graph
    return build_andhra_pradesh_graph()

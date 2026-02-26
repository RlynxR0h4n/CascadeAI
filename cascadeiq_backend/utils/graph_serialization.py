"""
Phase 2 — Deterministic graph serialization utilities.

Wraps existing serialize_graph() from graph_builder.
Provides canonical JSON bytes and SHA256 fingerprint.
NEVER mutates the graph.
"""

import hashlib
import json

import networkx as nx

from core.graph_builder import serialize_graph


def canonical_graph_json(graph: nx.MultiDiGraph) -> bytes:
    """
    Produce deterministic JSON bytes from graph.

    Uses sort_keys=True and compact separators for byte-identical output
    across invocations.
    """
    serialized = serialize_graph(graph)
    return json.dumps(serialized, sort_keys=True, separators=(",", ":")).encode("utf-8")


def graph_fingerprint(graph: nx.MultiDiGraph) -> str:
    """
    SHA256 hex digest of canonical graph JSON.

    Same graph → same fingerprint. Useful for integrity checks.
    """
    return hashlib.sha256(canonical_graph_json(graph)).hexdigest()

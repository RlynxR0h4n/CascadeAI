"""
Integration fallback tests.

Verifies:
  - DataHaven timeout → fallback hash returned
  - QUAI RPC failure → fallback tx_hash returned
  - ElevenLabs 500 → fallback audio paths returned
  - All failures → valid IntegrationResultModel
  - No exceptions leak to caller
"""

import asyncio
import pytest

from core.cascade_engine import simulate_cascade, CascadeResult


# ====================================================================
# HELPER — Build a CascadeResult from the base_graph for testing
# ====================================================================

def _make_cascade_result(base_graph) -> CascadeResult:
    """Run a real simulation to get a valid CascadeResult."""
    origin = next(iter(base_graph.nodes))
    return simulate_cascade(base_graph, origin)


# ====================================================================
# TEST: DataHaven fallback on timeout/failure
# ====================================================================

@pytest.mark.asyncio
async def test_datahaven_fallback_on_exception(base_graph, monkeypatch):
    """When DataHaven raises, integration_manager must return fallback hash."""
    from integrations import integration_manager
    from utils.exceptions import DataHavenException

    cascade_result = _make_cascade_result(base_graph)

    # Monkeypatch the DataHaven call to always raise
    async def _fail_datahaven(*args, **kwargs):
        raise DataHavenException("Simulated timeout")

    monkeypatch.setattr(
        "integrations.datahaven.store_incident_secure",
        _fail_datahaven,
    )

    result = await integration_manager.trigger_sponsor_integrations(
        cascade_result, "test-incident-001"
    )

    # Must always return a valid result (never crash)
    assert result is not None
    assert isinstance(result.datahaven_hash, str)
    assert result.integrations_status["datahaven"] in ("fallback", "disabled", "not_triggered")


# ====================================================================
# TEST: QUAI fallback on RPC failure
# ====================================================================

@pytest.mark.asyncio
async def test_quai_fallback_on_exception(base_graph, monkeypatch):
    """When QUAI raises, integration_manager must return fallback tx_hash."""
    from integrations import integration_manager
    from utils.exceptions import QuaiNetworkException

    cascade_result = _make_cascade_result(base_graph)

    # Monkeypatch the QUAI call to always raise
    async def _fail_quai(*args, **kwargs):
        raise QuaiNetworkException("Simulated RPC failure")

    monkeypatch.setattr(
        "integrations.quai_network.execute_cascade_contract",
        _fail_quai,
    )

    result = await integration_manager.trigger_sponsor_integrations(
        cascade_result, "test-incident-002"
    )

    assert result is not None
    assert isinstance(result.quai_transaction_hash, str)
    assert result.integrations_status["quai"] in ("fallback", "disabled", "not_triggered")


# ====================================================================
# TEST: ElevenLabs fallback on 500 response
# ====================================================================

@pytest.mark.asyncio
async def test_elevenlabs_fallback_on_exception(base_graph, monkeypatch):
    """When ElevenLabs raises, integration_manager must return fallback audio paths."""
    from integrations import integration_manager
    from utils.exceptions import ElevenLabsException

    cascade_result = _make_cascade_result(base_graph)

    # Monkeypatch the ElevenLabs call to always raise
    async def _fail_elevenlabs(*args, **kwargs):
        raise ElevenLabsException("Simulated 500 response")

    monkeypatch.setattr(
        "integrations.elevenlabs.generate_crisis_narration",
        _fail_elevenlabs,
    )

    result = await integration_manager.trigger_sponsor_integrations(
        cascade_result, "test-incident-003"
    )

    assert result is not None
    assert isinstance(result.audio_paths, dict)
    assert result.integrations_status["elevenlabs"] in ("fallback", "disabled", "not_triggered")


# ====================================================================
# TEST: All integrations fail simultaneously
# ====================================================================

@pytest.mark.asyncio
async def test_all_integrations_fail_gracefully(base_graph, monkeypatch):
    """When all three integrations fail, response must still be valid."""
    from integrations import integration_manager
    from utils.exceptions import DataHavenException, QuaiNetworkException, ElevenLabsException

    cascade_result = _make_cascade_result(base_graph)

    async def _fail_dh(*a, **k):
        raise DataHavenException("timeout")

    async def _fail_quai(*a, **k):
        raise QuaiNetworkException("rpc down")

    async def _fail_el(*a, **k):
        raise ElevenLabsException("500")

    monkeypatch.setattr("integrations.datahaven.store_incident_secure", _fail_dh)
    monkeypatch.setattr("integrations.quai_network.execute_cascade_contract", _fail_quai)
    monkeypatch.setattr("integrations.elevenlabs.generate_crisis_narration", _fail_el)

    result = await integration_manager.trigger_sponsor_integrations(
        cascade_result, "test-incident-004"
    )

    # Must NEVER crash — always returns valid IntegrationResultModel
    assert result is not None
    assert isinstance(result.datahaven_hash, str)
    assert isinstance(result.quai_transaction_hash, str)
    assert isinstance(result.audio_paths, dict)

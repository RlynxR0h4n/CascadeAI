import asyncio
import secrets
import time
from datetime import datetime, timezone

from config import settings
from core.cascade_engine import CascadeResult
from core.models import IntegrationResultModel
from integrations import datahaven, quai_network, elevenlabs
from integrations.datahaven import DataHavenResult
from integrations.quai_network import QuaiResult
from integrations.elevenlabs import AudioResult
from utils.crypto import compute_sha256
from utils.exceptions import (
    DataHavenException,
    QuaiNetworkException,
    ElevenLabsException,
)
from utils.logger import logger


async def trigger_sponsor_integrations(
    cascade_result: CascadeResult,
    incident_id: str,
) -> IntegrationResultModel:
    """
    FIX 5 — Execute all integrations CONCURRENTLY via asyncio.gather().

    Total latency = max(individual latencies), NOT sum.

    Each integration wrapped in safe_* function:
      - Has asyncio.wait_for() timeout
      - try/except returns typed fallback, NEVER raises
      - Failures do NOT cancel other integrations

    Returns: IntegrationResultModel with all fields populated
    """

    if cascade_result.cascade_probability < settings.CASCADE_PROBABILITY_THRESHOLD:
        return _no_trigger_result(incident_id)

    # Build incident payload for DataHaven
    incident_payload = {
        "incident_id": incident_id,
        "origin_node": cascade_result.origin_node,
        "cascade_log": [log.model_dump() for log in cascade_result.cascade_log],
        "cascade_depth": cascade_result.cascade_depth,
        "cascade_probability": cascade_result.cascade_probability,
        "population_affected": cascade_result.population_affected,
        "hospitals_affected": cascade_result.hospitals_affected,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    # ===== EXECUTION MODE TOGGLE =====
    if settings.STRICT_CRYPTO_CHAIN:
        # WHITEPAPER MODE — Sequential cryptographic chain.
        # DataHaven first → real hash fed to QUAI → then ElevenLabs.
        # Sacrifices latency for cryptographic purity.
        # Total latency = sum(individual latencies). Still timeout-bounded.
        dh_result = await _safe_datahaven(incident_payload, incident_id)
        quai_result = await _safe_quai_with_real_hash(
            cascade_result, incident_id, dh_result.hash
        )
        audio_result = await _safe_elevenlabs(cascade_result, incident_id)
    else:
        # FIX 5 — CONCURRENT EXECUTION (default / hackathon mode)
        # QUAI receives datahaven_hash="pending" due to concurrency.
        # Phase 3 — return_exceptions=True prevents one failure from cancelling others
        dh_result, quai_result, audio_result = await asyncio.gather(
            _safe_datahaven(incident_payload, incident_id),
            _safe_quai(cascade_result, incident_id),
            _safe_elevenlabs(cascade_result, incident_id),
            return_exceptions=True,
        )

        # Phase 3 — defense-in-depth: replace any leaked exceptions with fallbacks
        if isinstance(dh_result, BaseException):
            logger.log_integration_failure("DataHaven", str(dh_result), incident_id)
            dh_result = DataHavenResult(hash=compute_sha256(incident_payload), status="fallback")
        if isinstance(quai_result, BaseException):
            logger.log_integration_failure("QUAI", str(quai_result), incident_id)
            quai_result = QuaiResult(
                tx_hash="0x" + secrets.token_hex(32),
                block_number=int(time.time() * 1000) % 10000000,
                status="fallback",
            )
        if isinstance(audio_result, BaseException):
            logger.log_integration_failure("ElevenLabs", str(audio_result), incident_id)
            audio_result = AudioResult(
                audio_paths={
                    "cascade_detected": "static/audio/cascade_detected.mp3",
                    "cascade_contained": "static/audio/cascade_contained.mp3",
                },
                status="fallback",
            )

    return IntegrationResultModel(
        incident_id=incident_id,
        datahaven_hash=dh_result.hash,
        quai_transaction_hash=quai_result.tx_hash,
        quai_block_number=quai_result.block_number,
        audio_paths=audio_result.audio_paths,
        integrations_status={
            "datahaven": dh_result.status,
            "quai": quai_result.status,
            "elevenlabs": audio_result.status,
        },
    )


def _no_trigger_result(incident_id: str) -> IntegrationResultModel:
    """Return a result indicating integrations were not triggered (probability below threshold)."""
    return IntegrationResultModel(
        incident_id=incident_id,
        datahaven_hash="not_triggered",
        quai_transaction_hash="not_triggered",
        quai_block_number=0,
        audio_paths={
            "cascade_detected": "static/audio/cascade_detected.mp3",
            "cascade_contained": "static/audio/cascade_contained.mp3",
        },
        integrations_status={
            "datahaven": "not_triggered",
            "quai": "not_triggered",
            "elevenlabs": "not_triggered",
        },
    )


async def _safe_datahaven(payload: dict, incident_id: str) -> DataHavenResult:
    """Safe wrapper: timeout + fallback. NEVER raises."""
    try:
        if settings.DATAHAVEN_ENABLED:
            return await asyncio.wait_for(
                datahaven.store_incident_secure(payload, incident_id),
                timeout=settings.DATAHAVEN_TIMEOUT,
            )
        raise DataHavenException("Not enabled")
    except Exception as e:
        logger.log_integration_failure("DataHaven", str(e), incident_id)
        return DataHavenResult(hash=compute_sha256(payload), status="fallback")


async def _safe_quai(result: CascadeResult, incident_id: str) -> QuaiResult:
    """Safe wrapper: timeout + fallback. NEVER raises."""
    try:
        if settings.QUAI_ENABLED:
            return await asyncio.wait_for(
                quai_network.execute_cascade_contract(
                    origin_node=result.origin_node,
                    cascade_probability=result.cascade_probability,
                    population_affected=result.population_affected,
                    megawatts_rerouted=settings.MITIGATION_MEGAWATTS_REROUTED,
                    datahaven_hash="pending",  # concurrent — hash may not be ready
                    incident_id=incident_id,
                ),
                timeout=settings.QUAI_TIMEOUT,
            )
        raise QuaiNetworkException("Not enabled")
    except Exception as e:
        logger.log_integration_failure("QUAI", str(e), incident_id)
        # ISOLATION NOTE: secrets.token_hex() and time.time() are nondeterministic
        # but acceptable here because integration fallbacks are OUTSIDE the
        # deterministic core. These values must NEVER:
        #   - Influence cascade_probability, cascade_depth, or any CascadeResult field
        #   - Be hashed into deterministic audit hashes used for reproducibility testing
        # They exist solely as placeholder identifiers for offline/fallback display.
        return QuaiResult(
            tx_hash="0x" + secrets.token_hex(32),
            block_number=int(time.time() * 1000) % 10000000,
            status="fallback",
        )


async def _safe_quai_with_real_hash(
    result: CascadeResult, incident_id: str, datahaven_hash: str
) -> QuaiResult:
    """
    WHITEPAPER MODE ONLY — Sequential QUAI call with real DataHaven hash.
    Same timeout and fallback semantics as _safe_quai.
    Used only when STRICT_CRYPTO_CHAIN=True.
    """
    try:
        if settings.QUAI_ENABLED:
            return await asyncio.wait_for(
                quai_network.execute_cascade_contract(
                    origin_node=result.origin_node,
                    cascade_probability=result.cascade_probability,
                    population_affected=result.population_affected,
                    megawatts_rerouted=settings.MITIGATION_MEGAWATTS_REROUTED,
                    datahaven_hash=datahaven_hash,  # REAL hash — cryptographic chain intact
                    incident_id=incident_id,
                ),
                timeout=settings.QUAI_TIMEOUT,
            )
        raise QuaiNetworkException("Not enabled")
    except Exception as e:
        logger.log_integration_failure("QUAI", str(e), incident_id)
        return QuaiResult(
            tx_hash="0x" + secrets.token_hex(32),
            block_number=int(time.time() * 1000) % 10000000,
            status="fallback",
        )


async def _safe_elevenlabs(result: CascadeResult, incident_id: str) -> AudioResult:
    """Safe wrapper: timeout + fallback. NEVER raises."""
    try:
        if settings.ELEVENLABS_ENABLED:
            return await asyncio.wait_for(
                elevenlabs.generate_crisis_narration(
                    cascade_depth=result.cascade_depth,
                    population_affected=result.population_affected,
                    hospitals_affected=result.hospitals_affected,
                    incident_id=incident_id,
                ),
                timeout=settings.ELEVENLABS_TIMEOUT,
            )
        raise ElevenLabsException("Not enabled")
    except Exception as e:
        logger.log_integration_failure("ElevenLabs", str(e), incident_id)
        return AudioResult(
            audio_paths={
                "cascade_detected": "static/audio/cascade_detected.mp3",
                "cascade_contained": "static/audio/cascade_contained.mp3",
            },
            status="fallback",
        )

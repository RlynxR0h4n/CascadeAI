import asyncio
import time
from datetime import datetime, timezone

from config import settings
from core.cascade_engine import CascadeResult
from core.models import IntegrationResultModel
from integrations import datahaven, elevenlabs
from integrations.datahaven import DataHavenResult
from integrations.elevenlabs import AudioResult
from utils.crypto import compute_sha256
from utils.exceptions import (
    DataHavenException,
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

    Gating logic:
      - If DEBUG=True, probability gate is bypassed (integrations always run).
      - If cascade_probability < CASCADE_PROBABILITY_THRESHOLD, integrations
        are skipped and _no_trigger_result is returned.

    Returns: IntegrationResultModel with all fields populated
    """

    probability = cascade_result.cascade_probability
    threshold = settings.CASCADE_PROBABILITY_THRESHOLD

    # Structured logging — always log the gating decision
    logger._emit("integration_gate_check", {
        "incident_id": incident_id,
        "cascade_probability": probability,
        "threshold": threshold,
        "debug_mode": settings.DEBUG,
        "datahaven_enabled": settings.DATAHAVEN_ENABLED,
        "elevenlabs_enabled": settings.ELEVENLABS_ENABLED,
    })

    # Gate check — bypass in DEBUG mode so integrations always trigger
    if not settings.DEBUG and probability < threshold:
        logger._emit("integration_gate_blocked", {
            "incident_id": incident_id,
            "cascade_probability": probability,
            "threshold": threshold,
            "reason": "probability below threshold",
        })
        return _no_trigger_result(incident_id)

    # Log that integrations are proceeding
    logger.log_integration_trigger(
        cascade_probability=probability,
        population_affected=cascade_result.population_affected,
        incident_id=incident_id,
    )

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

    # FIX 5 — CONCURRENT EXECUTION
    # Phase 3 — return_exceptions=True prevents one failure from cancelling others
    dh_result, audio_result = await asyncio.gather(
        _safe_datahaven(incident_payload, incident_id),
        _safe_elevenlabs(cascade_result, incident_id),
        return_exceptions=True,
    )

    # Phase 3 — defense-in-depth: replace any leaked exceptions with fallbacks
    if isinstance(dh_result, BaseException):
        logger.log_integration_failure("DataHaven", str(dh_result), incident_id)
        dh_result = DataHavenResult(hash=compute_sha256(incident_payload), status="fallback")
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
        audio_paths=audio_result.audio_paths,
        integrations_status={
            "datahaven": dh_result.status,
            "elevenlabs": audio_result.status,
        },
    )


def _no_trigger_result(incident_id: str) -> IntegrationResultModel:
    """Return a result indicating integrations were not triggered (probability below threshold)."""
    return IntegrationResultModel(
        incident_id=incident_id,
        datahaven_hash="not_triggered",
        audio_paths={
            "cascade_detected": "static/audio/cascade_detected.mp3",
            "cascade_contained": "static/audio/cascade_contained.mp3",
        },
        integrations_status={
            "datahaven": "not_triggered",
            "elevenlabs": "not_triggered",
        },
    )


async def _safe_datahaven(payload: dict, incident_id: str) -> DataHavenResult:
    """Safe wrapper: timeout + fallback. NEVER raises."""
    logger._emit("integration_entry", {
        "integration": "DataHaven",
        "incident_id": incident_id,
        "enabled": settings.DATAHAVEN_ENABLED,
    })
    try:
        if settings.DATAHAVEN_ENABLED:
            result = await asyncio.wait_for(
                datahaven.store_incident_secure(payload, incident_id),
                timeout=settings.DATAHAVEN_TIMEOUT,
            )
            logger._emit("integration_exit", {
                "integration": "DataHaven",
                "incident_id": incident_id,
                "status": result.status,
            })
            return result
        raise DataHavenException("Not enabled")
    except Exception as e:
        logger.log_integration_failure("DataHaven", str(e), incident_id)
        return DataHavenResult(hash=compute_sha256(payload), status="fallback")


async def _safe_elevenlabs(result: CascadeResult, incident_id: str) -> AudioResult:
    """Safe wrapper: timeout + fallback. NEVER raises."""
    logger._emit("integration_entry", {
        "integration": "ElevenLabs",
        "incident_id": incident_id,
        "enabled": settings.ELEVENLABS_ENABLED,
    })
    try:
        if settings.ELEVENLABS_ENABLED:
            audio_result = await asyncio.wait_for(
                elevenlabs.generate_crisis_narration(
                    cascade_depth=result.cascade_depth,
                    population_affected=result.population_affected,
                    hospitals_affected=result.hospitals_affected,
                    incident_id=incident_id,
                ),
                timeout=settings.ELEVENLABS_TIMEOUT,
            )
            logger._emit("integration_exit", {
                "integration": "ElevenLabs",
                "incident_id": incident_id,
                "status": audio_result.status,
            })
            return audio_result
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

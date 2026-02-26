import json
import logging
import os
import sys
from datetime import datetime, timezone

from config import settings


def _get_file_handler(filepath: str) -> logging.FileHandler:
    """Create a file handler, ensuring parent directory exists."""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    handler = logging.FileHandler(filepath, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(message)s"))
    return handler


def _get_stream_handler() -> logging.StreamHandler:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter("[%(asctime)s] %(levelname)s %(name)s — %(message)s")
    )
    return handler


class CascadeLogger:
    """Structured JSON logging for all cascade events."""

    def __init__(self):
        self._logger = logging.getLogger("cascadeiq")
        self._logger.setLevel(getattr(logging, settings.LOG_LEVEL, logging.INFO))

        if not self._logger.handlers:
            self._logger.addHandler(_get_stream_handler())
            self._logger.addHandler(_get_file_handler(settings.LOG_FILE))

    def _emit(self, event: str, data: dict) -> None:
        entry = {
            "event": event,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **data,
        }
        if settings.STRUCTURED_LOGGING:
            self._logger.info(json.dumps(entry, default=str))
        else:
            self._logger.info(f"{event}: {data}")

    def log_cascade_start(self, origin_node: str, incident_id: str) -> None:
        self._emit("cascade_start", {
            "origin_node": origin_node,
            "incident_id": incident_id,
        })

    def log_cascade_complete(
        self,
        origin_node: str,
        cascade_depth: int,
        cascade_probability: float,
        incident_id: str,
    ) -> None:
        self._emit("cascade_complete", {
            "origin_node": origin_node,
            "cascade_depth": cascade_depth,
            "cascade_probability": cascade_probability,
            "incident_id": incident_id,
        })

    def log_integration_trigger(
        self,
        cascade_probability: float,
        population_affected: int,
        incident_id: str,
    ) -> None:
        self._emit("integration_trigger", {
            "cascade_probability": cascade_probability,
            "population_affected": population_affected,
            "incident_id": incident_id,
        })

    def log_integration_success(
        self, name: str, result: dict, incident_id: str
    ) -> None:
        self._emit("integration_success", {
            "integration": name,
            "result": result,
            "incident_id": incident_id,
        })

    def log_integration_failure(
        self, name: str, error: str, incident_id: str
    ) -> None:
        self._emit("integration_failure", {
            "integration": name,
            "error": error,
            "incident_id": incident_id,
        })


class AuditLogger:
    """Append-only incident audit trail to JSONL file."""

    def __init__(self):
        self._logger = logging.getLogger("cascadeiq.audit")
        self._logger.setLevel(logging.INFO)

        if not self._logger.handlers:
            self._logger.addHandler(_get_file_handler(settings.AUDIT_FILE))

    def log_incident(self, incident_id: str, incident_data: dict) -> None:
        entry = {
            "incident_id": incident_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "data": incident_data,
        }
        self._logger.info(json.dumps(entry, default=str))


# Module-level singleton instances
logger = CascadeLogger()
audit_logger = AuditLogger()

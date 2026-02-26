import base64
import hashlib
import json
import os
from dataclasses import dataclass

import httpx
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from config import settings
from utils.crypto import compute_sha256, compute_merkle_hash
from utils.exceptions import DataHavenException


@dataclass
class DataHavenResult:
    hash: str
    status: str  # "success" | "fallback" | "disabled"


async def store_incident_secure(incident_data: dict, incident_id: str) -> DataHavenResult:
    """
    Encrypt and upload incident to DataHaven.

    Args:
        incident_data: cascade telemetry + metrics
        incident_id: FIX 7 — included in payload for traceability

    Process:
      1. Serialize with sort_keys=True (deterministic)
      2. Compute SHA256 hash of serialized JSON BEFORE encryption
      3. Encrypt with AES-256-GCM (key from config)
      4. Upload encrypted payload via httpx.AsyncClient (NOT requests)
      5. Return Merkle hash

    Timeout: settings.DATAHAVEN_TIMEOUT (2s)
    Raises: DataHavenException (caught by integration_manager)
    """
    if not settings.DATAHAVEN_ENABLED:
        raise DataHavenException("DataHaven is not enabled")

    if not settings.DATAHAVEN_ENDPOINT:
        raise DataHavenException("DataHaven endpoint not configured")

    # If encryption key is missing, return disabled status
    if not settings.DATAHAVEN_ENCRYPTION_KEY:
        return DataHavenResult(hash="", status="disabled")

    # === AES-256 KEY VALIDATION ===
    # AES-256 requires exactly 32 bytes = 64 hex characters
    raw_key = settings.DATAHAVEN_ENCRYPTION_KEY.strip()
    if raw_key.startswith("0x") or raw_key.startswith("0X"):
        raw_key = raw_key[2:]

    if len(raw_key) != 64:
        import logging
        logging.getLogger("cascadeiq").error(
            f"DataHaven encryption key invalid: expected 64 hex chars, got {len(raw_key)}"
        )
        return DataHavenResult(hash="", status="disabled")

    try:
        key = bytes.fromhex(raw_key)
    except ValueError:
        import logging
        logging.getLogger("cascadeiq").error(
            "DataHaven encryption key contains invalid hex characters"
        )
        return DataHavenResult(hash="", status="disabled")

    # Deterministic serialization
    serialized = json.dumps(incident_data, sort_keys=True, separators=(",", ":")).encode()

    # Compute SHA256 hash BEFORE encryption (deterministic hash of original JSON)
    content_hash = hashlib.sha256(serialized).hexdigest()

    # AES-256-GCM encryption
    nonce = os.urandom(12)  # 12-byte random nonce (GCM requirement)
    aesgcm = AESGCM(key)
    ciphertext_and_tag = aesgcm.encrypt(nonce, serialized, None)
    encrypted_payload = base64.b64encode(nonce + ciphertext_and_tag).decode()

    # Build upload payload with encrypted data
    payload = {
        "incident_id": incident_id,
        "data": encrypted_payload,
        "hash": content_hash,
    }

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                settings.DATAHAVEN_ENDPOINT,
                json=payload,
                headers={
                    "Authorization": f"Bearer {settings.DATAHAVEN_API_KEY}",
                    "Content-Type": "application/json",
                },
                timeout=settings.DATAHAVEN_TIMEOUT,
            )
            response.raise_for_status()
            result = response.json()
            return DataHavenResult(
                hash=result.get("merkle_hash", compute_merkle_hash([incident_data])),
                status="success",
            )
    except Exception as e:
        raise DataHavenException(f"DataHaven upload failed: {e}")

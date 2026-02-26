import hashlib
import json


def compute_sha256(data: dict) -> str:
    """
    Deterministic SHA256 of dict.
    Uses json.dumps(sort_keys=True, separators=(',', ':')) for reproducibility.
    Returns 64-char hex string.
    """
    canonical = json.dumps(data, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def compute_merkle_hash(items: list) -> str:
    """Build Merkle tree from items, return root hash."""
    if not items:
        return hashlib.sha256(b"").hexdigest()

    # Leaf hashes
    hashes = []
    for item in items:
        if isinstance(item, dict):
            canonical = json.dumps(item, sort_keys=True, separators=(",", ":"))
        else:
            canonical = str(item)
        hashes.append(hashlib.sha256(canonical.encode("utf-8")).hexdigest())

    # Build tree bottom-up
    while len(hashes) > 1:
        next_level = []
        for i in range(0, len(hashes), 2):
            left = hashes[i]
            right = hashes[i + 1] if i + 1 < len(hashes) else left
            combined = hashlib.sha256((left + right).encode("utf-8")).hexdigest()
            next_level.append(combined)
        hashes = next_level

    return hashes[0]


def generate_deterministic_incident_hash(incident_data: dict) -> str:
    """SHA256 excluding timestamp fields (for reproducibility testing)."""
    filtered = {
        k: v for k, v in incident_data.items()
        if k not in ("timestamp", "analysis_timestamp")
    }
    return compute_sha256(filtered)

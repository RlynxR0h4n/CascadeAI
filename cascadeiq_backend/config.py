from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # ===== Server =====
    APP_NAME: str = "CascadeIQ"
    DEBUG: bool = False
    PORT: int = 8000
    HOST: str = "0.0.0.0"

    # ===== CORS =====
    FRONTEND_URL: str = "http://localhost:5173"
    CORS_ORIGINS: str = "http://localhost:5173"

    # ===== Graph & State =====
    GRAPH_CACHE_FILE: str = "static/graphs/default_graph.json"
    LOG_FILE: str = "logs/cascade_events.jsonl"
    AUDIT_FILE: str = "logs/audit_trail.jsonl"

    # ===== DataHaven (Optional) =====
    DATAHAVEN_API_KEY: Optional[str] = None
    DATAHAVEN_ENDPOINT: Optional[str] = None
    DATAHAVEN_ENCRYPTION_KEY: Optional[str] = None
    DATAHAVEN_ENABLED: bool = False

    # ===== QUAI Network (Optional) =====
    QUAI_RPC_ENDPOINT: Optional[str] = None
    QUAI_CONTRACT_ADDRESS: Optional[str] = None
    QUAI_PRIVATE_KEY: Optional[str] = None
    QUAI_ENABLED: bool = False
    QUAI_CHAIN_ID: int = 9000

    # ===== ElevenLabs (Optional) =====
    ELEVENLABS_API_KEY: Optional[str] = None
    ELEVENLABS_VOICE_ID: str = "21m00Tcm4TlvDq8ikWAM"
    ELEVENLABS_MODEL: str = "eleven_turbo_v2"
    ELEVENLABS_ENABLED: bool = False

    # ===== Cascade Engine (Tunable) =====
    FAILURE_THRESHOLD_MULTIPLIER: float = 1.2
    CASCADE_PROBABILITY_THRESHOLD: float = 75.0
    
    MAX_CASCADE_WAVES: int = 5
    SIMULATION_TIMEOUT_MS: int = 200

    # ===== Cascade Probability Weights (must sum to 1.0) — FIX 4 =====
    CASCADE_WEIGHT_DEPTH: float = 0.30
    CASCADE_WEIGHT_HOSPITAL: float = 0.30
    CASCADE_WEIGHT_POPULATION: float = 0.40

    # ===== Mitigation — FIX 8 =====
    MITIGATION_LOAD_REDUCTION_FACTOR: float = 0.30
    MITIGATION_MEGAWATTS_REROUTED: float = 50.0

    # ===== Adversarial Cache — FIX 6 =====
    ADVERSARIAL_CACHE_TTL_SECONDS: int = 3600

    # ===== Integration Timeouts (seconds) — HARDENING =====
    DATAHAVEN_TIMEOUT: float = 2.0
    QUAI_TIMEOUT: float = 2.0
    ELEVENLABS_TIMEOUT: float = 3.0

    # ===== Cryptographic Sequencing — Whitepaper Mode =====
    # When False (default): integrations run concurrently via asyncio.gather().
    #   QUAI receives datahaven_hash="pending" (hackathon/demo mode).
    # When True: integrations run sequentially — DataHaven first, then QUAI
    #   with the real datahaven_hash, then ElevenLabs. Sacrifices latency
    #   for cryptographic chain purity. Still bounded by per-integration timeouts.
    STRICT_CRYPTO_CHAIN: bool = False

    # ===== Telemetry =====
    TELEMETRY_INTERVAL_SECONDS: float = 2.0

    # ===== Logging =====
    LOG_LEVEL: str = "INFO"
    STRUCTURED_LOGGING: bool = True

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()

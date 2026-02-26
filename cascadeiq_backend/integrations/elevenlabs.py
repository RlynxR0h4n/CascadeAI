import os
from dataclasses import dataclass, field
from typing import Dict

import httpx

from config import settings
from utils.exceptions import ElevenLabsException


@dataclass
class AudioResult:
    audio_paths: Dict[str, str] = field(default_factory=dict)
    status: str = "fallback"  # "success" | "fallback"


async def generate_crisis_narration(
    cascade_depth: int,
    population_affected: int,
    hospitals_affected: int,
    incident_id: str,
) -> AudioResult:
    """
    Generate two MP3 narrations via ElevenLabs eleven_turbo_v2.

    Script 1: "Critical infrastructure cascade detected..."
    Script 2: "Cascade propagation contained after {depth} waves..."

    Uses httpx.AsyncClient (NOT requests).

    Timeout: settings.ELEVENLABS_TIMEOUT (3s)
    Raises: ElevenLabsException (caught by integration_manager)
    """
    if not settings.ELEVENLABS_ENABLED:
        raise ElevenLabsException("ElevenLabs is not enabled")

    if not settings.ELEVENLABS_API_KEY:
        raise ElevenLabsException("ElevenLabs API key not configured")

    scripts = {
        "cascade_detected": (
            f"Critical infrastructure cascade detected. "
            f"{population_affected:,} people affected across {hospitals_affected} hospitals. "
            f"Cascade depth: {cascade_depth} waves. Emergency protocols activated."
        ),
        "cascade_contained": (
            f"Cascade propagation contained after {cascade_depth} waves. "
            f"Mitigation systems engaged. Restoring normal operations. "
            f"Incident ID: {incident_id}."
        ),
    }

    audio_paths = {}
    api_url = f"https://api.elevenlabs.io/v1/text-to-speech/{settings.ELEVENLABS_VOICE_ID}"

    try:
        async with httpx.AsyncClient() as client:
            for script_name, script_text in scripts.items():
                response = await client.post(
                    api_url,
                    json={
                        "text": script_text,
                        "model_id": settings.ELEVENLABS_MODEL,
                        "voice_settings": {
                            "stability": 0.75,
                            "similarity_boost": 0.75,
                        },
                    },
                    headers={
                        "xi-api-key": settings.ELEVENLABS_API_KEY,
                        "Content-Type": "application/json",
                    },
                    timeout=settings.ELEVENLABS_TIMEOUT,
                )
                response.raise_for_status()

                # Save audio file
                output_path = f"static/audio/{script_name}_{incident_id}.mp3"
                os.makedirs(os.path.dirname(output_path), exist_ok=True)
                with open(output_path, "wb") as f:
                    f.write(response.content)

                audio_paths[script_name] = output_path

        return AudioResult(audio_paths=audio_paths, status="success")
    except Exception as e:
        raise ElevenLabsException(f"ElevenLabs generation failed: {e}")

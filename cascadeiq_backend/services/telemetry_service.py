import asyncio
import math
import time
from datetime import datetime, timezone

from config import settings
from core.models import TelemetryModel

# Module-level lock — C3: singleton at import
_connections_lock = asyncio.Lock()


class TelemetryBroadcaster:
    """
    FIX 10 — Thread-safe telemetry broadcaster.

    Safety contract:
      - _connections is a set (O(1) add/remove)
      - Lock protects all mutations to _connections
      - Broadcast iterates over frozen snapshot (copy)
      - Dead connections collected separately, removed after iteration
      - Lock NEVER held during send_json() (network I/O outside lock)
    """

    def __init__(self):
        self.connections: set = set()
        self.base_time = time.time()

    async def connect(self, websocket):
        await websocket.accept()
        async with _connections_lock:
            self.connections.add(websocket)

    async def disconnect(self, websocket):
        async with _connections_lock:
            self.connections.discard(websocket)

    def generate_snapshot(self) -> TelemetryModel:
        """
        Pure computation — no I/O, no locks.

        Uses sinusoidal functions + time offset for realistic fluctuation.
        Deterministic for same wall-clock time.
        """
        elapsed = time.time() - self.base_time
        return TelemetryModel(
            timestamp=datetime.now(timezone.utc),
            transformer_temperature=45.0 + 5.0 * math.sin(elapsed / 30),
            power_load_percent=65.0 + 10.0 * math.sin(elapsed / 45),
            water_pressure=4.2 + 0.3 * math.sin(elapsed / 20),
            network_latency_ms=35.0 + 5.0 * math.sin(elapsed / 15),
        )

    async def broadcast_loop(self):
        """Background task: broadcast telemetry every TELEMETRY_INTERVAL_SECONDS."""
        while True:
            snapshot = self.generate_snapshot()

            # Freeze connection set under lock (C5: no mutation during iteration)
            async with _connections_lock:
                current_connections = set(self.connections)

            # Send OUTSIDE lock (C4: no await while holding lock)
            dead = set()
            for ws in current_connections:
                try:
                    await ws.send_json(snapshot.model_dump(mode="json"))
                except Exception:
                    dead.add(ws)

            # Remove dead connections under lock
            if dead:
                async with _connections_lock:
                    self.connections -= dead

            await asyncio.sleep(settings.TELEMETRY_INTERVAL_SECONDS)


# Module-level singleton
broadcaster = TelemetryBroadcaster()

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from services.telemetry_service import broadcaster

router = APIRouter()


@router.websocket("/ws/telemetry")
async def websocket_telemetry(websocket: WebSocket):
    """
    Persistent WebSocket for live telemetry.

    Streams TelemetryModel JSON every TELEMETRY_INTERVAL_SECONDS.
    Uses TelemetryBroadcaster with asyncio.Lock safety.
    """
    await broadcaster.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await broadcaster.disconnect(websocket)

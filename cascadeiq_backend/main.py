import asyncio
import os
import time

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from config import settings
from core.graph_builder import build_andhra_pradesh_graph
from core.graph_validator import validate_graph
from services.telemetry_service import broadcaster
from api import routes as api_routes
from api import websocket as ws_routes

app = FastAPI(title=settings.APP_NAME, version="2.1")

# Parse CORS origins from comma-separated config string
_cors_origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
if not _cors_origins:
    _cors_origins = ["http://localhost:5173"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files (audio fallbacks)
os.makedirs("static", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

# Routes
app.include_router(api_routes.router)
app.include_router(ws_routes.router)

# Module-level base_graph — loaded once at startup, never mutated
base_graph = None

# Phase 9 — monotonic startup time for uptime calculation
startup_time: float = 0.0


@app.on_event("startup")
async def startup():
    import logging
    log = logging.getLogger("cascadeiq")

    global base_graph, startup_time
    base_graph = build_andhra_pradesh_graph()
    validate_graph(base_graph)  # Phase 1 — fail fast if graph is invalid
    startup_time = time.monotonic()
    asyncio.create_task(broadcaster.broadcast_loop())

    # Log integration configuration at startup for diagnostics
    log.info(
        f"[STARTUP] DEBUG={settings.DEBUG} | "
        f"CASCADE_PROBABILITY_THRESHOLD={settings.CASCADE_PROBABILITY_THRESHOLD} | "
        f"DATAHAVEN_ENABLED={settings.DATAHAVEN_ENABLED} | "
        f"ELEVENLABS_ENABLED={settings.ELEVENLABS_ENABLED}"
    )


# Run: uvicorn main:app --reload --port 8000

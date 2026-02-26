"""
Phase 8 — Health endpoint test.

Verifies:
  - GET /health returns 200
  - Response matches HealthCheckResponseModel schema
  - Phase 9 fields are present
"""

import pytest

from httpx import AsyncClient, ASGITransport


@pytest.mark.asyncio
async def test_health_endpoint():
    """GET /health must return 200 with valid HealthCheckResponseModel."""
    from main import app, startup

    # Trigger startup to build graph and set startup_time
    await startup()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health")

    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "healthy"
    assert "timestamp" in data
    assert "integrations" in data
    assert isinstance(data["integrations"], list)
    assert data["graph_nodes"] > 0
    assert data["graph_edges"] > 0

    # Phase 9 fields
    assert "graph_validation_ok" in data
    assert data["graph_validation_ok"] is True
    assert "uptime_seconds" in data
    assert isinstance(data["uptime_seconds"], (int, float))

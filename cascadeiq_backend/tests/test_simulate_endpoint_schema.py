"""
Simulate endpoint schema validation tests.

Verifies:
  - POST /simulate/{node_id} returns 200 with valid schema
  - All expected fields present in response
  - Invalid node_id returns 400
  - Response model fields are correctly typed
"""

import pytest
from httpx import AsyncClient, ASGITransport


@pytest.mark.asyncio
async def test_simulate_returns_valid_schema(base_graph):
    """POST /simulate/{valid_node} must return all expected fields."""
    from main import app, startup

    await startup()

    node_id = next(iter(base_graph.nodes))

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(f"/simulate/{node_id}")

    assert response.status_code == 200

    data = response.json()

    # ===== Required top-level fields =====
    assert "incident_id" in data
    assert isinstance(data["incident_id"], str)
    assert len(data["incident_id"]) > 0

    assert "origin_node" in data
    assert data["origin_node"] == node_id

    assert "cascade_log" in data
    assert isinstance(data["cascade_log"], list)

    assert "cascade_depth" in data
    assert isinstance(data["cascade_depth"], int)

    assert "cascade_probability" in data
    assert isinstance(data["cascade_probability"], (int, float))
    assert 0 <= data["cascade_probability"] <= 100

    assert "time_to_collapse_seconds" in data
    assert isinstance(data["time_to_collapse_seconds"], (int, float))

    assert "hospitals_affected" in data
    assert isinstance(data["hospitals_affected"], int)

    assert "population_affected" in data
    assert isinstance(data["population_affected"], int)

    # ===== Nested objects =====
    assert "final_graph_state" in data
    graph_state = data["final_graph_state"]
    assert "nodes" in graph_state
    assert "edges" in graph_state
    assert "total_nodes" in graph_state
    assert "total_edges" in graph_state

    assert "mitigation" in data
    mitigation = data["mitigation"]
    assert "mitigation_applied" in mitigation
    assert isinstance(mitigation["mitigation_applied"], bool)
    assert "mitigation_status" in mitigation
    assert "nodes_stabilized" in mitigation

    # ===== Integration fields =====
    assert "datahaven_hash" in data
    assert isinstance(data["datahaven_hash"], str)

    assert "quai_transaction_hash" in data
    assert isinstance(data["quai_transaction_hash"], str)

    assert "audio_paths" in data
    assert isinstance(data["audio_paths"], dict)

    assert "integrations_status" in data
    assert isinstance(data["integrations_status"], dict)


@pytest.mark.asyncio
async def test_simulate_invalid_node_returns_400():
    """POST /simulate/{invalid_node} must return 400."""
    from main import app, startup

    await startup()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/simulate/nonexistent_node_xyz")

    assert response.status_code == 400
    data = response.json()
    assert "detail" in data


@pytest.mark.asyncio
async def test_cascade_log_entries_schema(base_graph):
    """Each cascade_log entry must have wave, failed_nodes, newly_failed."""
    from main import app, startup

    await startup()

    node_id = next(iter(base_graph.nodes))

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(f"/simulate/{node_id}")

    assert response.status_code == 200
    data = response.json()

    for entry in data["cascade_log"]:
        assert "wave" in entry
        assert isinstance(entry["wave"], int)
        assert "failed_nodes" in entry
        assert isinstance(entry["failed_nodes"], list)
        assert "newly_failed" in entry
        assert isinstance(entry["newly_failed"], int)

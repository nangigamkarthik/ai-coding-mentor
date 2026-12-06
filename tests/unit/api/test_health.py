import pytest


@pytest.mark.asyncio
async def test_root_endpoint(api_client):
    response = await api_client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "online"
    assert data["name"] == "CodeMentor AI"
    assert "version" in data
    assert "api_v1" in data


@pytest.mark.asyncio
async def test_health_endpoint(api_client):
    response = await api_client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["environment"] == "development"
    assert "timestamp" in data
    assert data["services"]["database"] == "in-memory"
    assert data["services"]["redis"] == "disabled"
    assert data["services"]["qdrant"] == "disabled"
    # Verify request headers
    assert "x-request-id" in response.headers
    assert "x-process-time-ms" in response.headers

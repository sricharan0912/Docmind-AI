"""Health endpoint smoke tests — run without any external services."""
from unittest.mock import AsyncMock, patch

import pytest


@pytest.mark.asyncio
async def test_liveness_returns_alive(client, auth_headers):
    response = client.get("/v1/health/liveness")
    assert response.status_code == 200
    assert response.json()["status"] == "alive"


@pytest.mark.asyncio
async def test_root_endpoint(client):
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "DocMind AI"


@pytest.mark.asyncio
async def test_health_endpoint_structure(client, auth_headers):
    with (
        patch("app.api.health._check_pinecone", new_callable=AsyncMock, return_value="ok"),
        patch("app.api.health._check_redis", new_callable=AsyncMock, return_value="ok"),
        patch("app.api.health._check_firestore", new_callable=AsyncMock, return_value="ok"),
    ):
        response = client.get("/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "version" in data
    assert "dependencies" in data
    assert data["dependencies"]["pinecone"] == "ok"

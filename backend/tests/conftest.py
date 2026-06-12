"""Shared pytest fixtures for DocMind backend tests."""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, MagicMock, patch

from app.config import Settings


@pytest.fixture
def settings() -> Settings:
    """Return a test Settings instance with fake credentials."""
    return Settings(
        openai_api_key="sk-test",
        voyage_api_key="pa-test",
        pinecone_api_key="pcsk-test",
        pinecone_index_name="docmind-test",
        pinecone_environment="us-east-1-aws",
        tavily_api_key="tvly-test",
        gcp_project_id="test-project",
        gcp_bucket_name="test-bucket",
        api_key="test-api-key",
        redis_url="redis://localhost:6379",
        cloud_tasks_service_url="http://localhost:8000",
    )


@pytest.fixture
def client(settings: Settings):
    """FastAPI test client with settings override."""
    from app.main import create_app
    from app.config import get_settings

    app = create_app()
    app.dependency_overrides[get_settings] = lambda: settings

    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


@pytest.fixture
def auth_headers() -> dict[str, str]:
    return {"X-API-Key": "test-api-key"}

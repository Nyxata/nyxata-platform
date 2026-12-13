import pytest
from httpx import AsyncClient

from app.main import create_application


@pytest.mark.asyncio
async def test_openapi_json(client: AsyncClient) -> None:
    """Ensure OpenAPI 3 schema generates properly with all routers registered."""
    response = await client.get("/api/v1/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert "openapi" in schema
    assert "paths" in schema
    assert "/api/v1/health" in schema["paths"]
    assert "/api/v1/rules" in schema["paths"]
    assert "/api/v1/scans" in schema["paths"]


def test_app_factory() -> None:
    """Test app factory initializes FastAPI instance."""
    app_instance = create_application()
    assert app_instance.title == "AI Security Platform"
    assert app_instance.version == "0.1.0"

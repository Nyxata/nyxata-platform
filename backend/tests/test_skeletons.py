import uuid

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_auth_skeletons_return_501(client: AsyncClient) -> None:
    """Verify that skeleton auth endpoints return 501."""
    res = await client.post(
        "/api/v1/auth/login",
        json={"email": "test@example.com", "password": "password123"},
    )
    assert res.status_code == 501
    assert "not implemented" in res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_audit_logs_unauthenticated_returns_401(client: AsyncClient) -> None:
    """Verify that audit logs list endpoint enforces authentication."""
    res = await client.get("/api/v1/audit-logs")
    assert res.status_code == 401
    assert "not authenticated" in res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_audit_log_detail_unauthenticated_returns_401(client: AsyncClient) -> None:
    """Verify that audit log detail endpoint enforces authentication."""
    res = await client.get(f"/api/v1/audit-logs/{uuid.uuid4()}")
    assert res.status_code == 401
    assert "not authenticated" in res.json()["detail"].lower()

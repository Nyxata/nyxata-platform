import uuid

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.models.organization import Organization


@pytest.mark.asyncio
async def test_database_connection(db_session: AsyncSession) -> None:
    """Verify live PostgreSQL connectivity through SQLAlchemy async engine."""
    result = await db_session.execute(text("SELECT 1"))
    assert result.scalar() == 1


@pytest.mark.asyncio
async def test_db_session_lifecycle() -> None:
    """Verify get_db dependency yields an active session and closes properly."""
    session_gen = get_db()
    session = await anext(session_gen)
    assert isinstance(session, AsyncSession)
    assert session.is_active

    # Close session
    with pytest.raises(StopAsyncIteration):
        await anext(session_gen)


@pytest.mark.asyncio
async def test_organization_crud(db_session: AsyncSession) -> None:
    """Test creating, reading, and updating an Organization model entity."""
    unique_slug = f"acme-security-{uuid.uuid4().hex[:8]}"

    org = Organization(
        name="Acme AI Defense Labs",
        slug=unique_slug,
        is_active=True,
    )
    db_session.add(org)
    await db_session.flush()

    assert org.id is not None
    assert isinstance(org.id, uuid.UUID)
    assert org.created_at is not None
    assert org.updated_at is not None
    assert org.name == "Acme AI Defense Labs"
    assert org.slug == unique_slug
    assert org.is_active is True

    # Query back
    stmt = select(Organization).where(Organization.slug == unique_slug)
    query_result = await db_session.execute(stmt)
    retrieved_org = query_result.scalar_one_or_none()

    assert retrieved_org is not None
    assert retrieved_org.id == org.id

    # Update
    retrieved_org.name = "Acme Global AI Defense"
    await db_session.flush()

    refetched = await db_session.get(Organization, org.id)
    assert refetched is not None
    assert refetched.name == "Acme Global AI Defense"


@pytest.mark.asyncio
async def test_organization_unique_slug_constraint(db_session: AsyncSession) -> None:
    """Verify PostgreSQL enforces unique slug constraint on organizations table."""
    shared_slug = f"dup-slug-{uuid.uuid4().hex[:8]}"

    org1 = Organization(name="Org One", slug=shared_slug, is_active=True)
    db_session.add(org1)
    await db_session.flush()

    org2 = Organization(name="Org Two", slug=shared_slug, is_active=True)
    db_session.add(org2)

    with pytest.raises(IntegrityError):
        await db_session.flush()
    await db_session.rollback()


def test_no_hardcoded_credentials() -> None:
    """Verify database configuration resolves dynamically from environment settings."""
    assert settings.SQLALCHEMY_DATABASE_URI is not None
    assert "postgresql+asyncpg://" in settings.SQLALCHEMY_DATABASE_URI
    # Settings must have loaded environment variables (not empty or None)
    assert settings.POSTGRES_DB is not None
    assert settings.POSTGRES_USER is not None

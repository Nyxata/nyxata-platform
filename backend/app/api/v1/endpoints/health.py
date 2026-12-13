from fastapi import APIRouter, Depends, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.schemas.common import HealthCheckResponse

router = APIRouter()


@router.get(
    "/health",
    response_model=HealthCheckResponse,
    status_code=status.HTTP_200_OK,
    summary="Health check endpoint",
)
async def check_health(
    db: AsyncSession = Depends(get_db),
) -> HealthCheckResponse:
    """Return backend health and live database readiness status."""
    db_status = "ready"
    try:
        await db.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"

    return HealthCheckResponse(
        status="healthy" if db_status == "ready" else "degraded",
        environment=settings.ENVIRONMENT,
        version="0.1.0",
        database=db_status,
    )

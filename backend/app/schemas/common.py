from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class HealthCheckResponse(BaseModel):
    status: str = Field(default="ok", description="Service health status")
    environment: str = Field(..., description="Running environment")
    version: str = Field(..., description="Backend API version")
    database: str = Field(default="connected", description="Database connection status")


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    total_pages: int

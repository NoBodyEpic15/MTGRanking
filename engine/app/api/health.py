"""Health check endpoint for FastAPI service and PostgreSQL connectivity."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app.config import get_settings
from app.db import check_db_connection

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    """Health check response schema."""

    status: str
    version: str
    database: str


@router.get("/health", response_model=HealthResponse)
def get_health() -> HealthResponse:
    """Return engine readiness and database connectivity status."""
    settings = get_settings()
    return HealthResponse(
        status="ok",
        version=settings.engine_version,
        database=check_db_connection(),
    )

"""FastAPI application entrypoint for MTGRanking."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.combos import router as combos_router
from app.api.health import router as health_router
from app.api.importers import router as importers_router
from app.config import get_settings


def create_app() -> FastAPI:
    """Build and configure the FastAPI application instance."""
    settings = get_settings()
    app = FastAPI(
        title="MTGRanking Engine API",
        version=settings.engine_version,
        description="Context-aware Magic: The Gathering Commander (EDH) deck analyzer.",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router)
    app.include_router(health_router, prefix="/api")
    app.include_router(importers_router, prefix="/api/v1")
    app.include_router(combos_router, prefix="/api/v1")

    return app


app = create_app()

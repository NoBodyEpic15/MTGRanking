"""FastAPI application entrypoint for MTGRanking."""

from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.analyze import router as analyze_router
from app.api.combos import router as combos_router
from app.api.health import router as health_router
from app.api.importers import router as importers_router
from app.api.intelligence import router as intelligence_router
from app.api.samples import router as samples_router
from app.config import get_settings


def _build_cors_origins() -> list[str]:
    """Combine configured CORS origins, FRONTEND_ORIGIN env var, and local Vite origins."""
    settings = get_settings()
    candidates: list[str] = [
        *settings.cors_origin_list,
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]
    frontend_origin = os.getenv("FRONTEND_ORIGIN", "")
    if frontend_origin:
        candidates.extend(item.strip() for item in frontend_origin.split(",") if item.strip())

    deduped: list[str] = []
    for origin in candidates:
        normalized = origin.rstrip("/")
        if normalized and normalized not in deduped:
            deduped.append(normalized)
    return deduped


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
        allow_origins=_build_cors_origins(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router)
    app.include_router(health_router, prefix="/api")
    app.include_router(importers_router, prefix="/api/v1")
    app.include_router(combos_router, prefix="/api/v1")
    app.include_router(analyze_router, prefix="/api/v1")
    app.include_router(intelligence_router, prefix="/api/v1")
    app.include_router(samples_router, prefix="/api/v1")

    return app


app = create_app()

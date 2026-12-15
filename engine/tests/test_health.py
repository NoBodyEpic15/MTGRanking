"""Unit tests for FastAPI health endpoints and database URL normalization."""

from __future__ import annotations

import os

from fastapi.testclient import TestClient

from app.db import check_db_connection, normalize_sqlalchemy_url
from app.main import app


def test_health_endpoints() -> None:
    client = TestClient(app)

    for path in ("/health", "/api/health"):
        response = client.get(path)
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "ok"
        assert body["version"] == "0.1.0"
        if os.environ.get("DATABASE_URL"):
            assert body["database"] == "connected"
        else:
            assert body["database"] in {"unconfigured", "connected", "unavailable"}


def test_normalize_sqlalchemy_url() -> None:
    assert (
        normalize_sqlalchemy_url("postgresql://user:pass@host:5432/db")
        == "postgresql+psycopg://user:pass@host:5432/db"
    )
    assert (
        normalize_sqlalchemy_url("postgres://user:pass@host:5432/db")
        == "postgresql+psycopg://user:pass@host:5432/db"
    )
    assert (
        normalize_sqlalchemy_url("postgresql+psycopg://user:pass@host:5432/db")
        == "postgresql+psycopg://user:pass@host:5432/db"
    )


def test_check_db_connection_unconfigured() -> None:
    assert check_db_connection("") == "unconfigured"

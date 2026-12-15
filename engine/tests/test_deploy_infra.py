"""Unit tests for deployment readiness: Supabase SSL/pooler settings, /health, and CORS."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.db import (
    build_db_connect_args,
    check_db_connection,
    is_supabase_host,
    is_supabase_pooler_url,
    normalize_sqlalchemy_url,
)
from app.main import create_app
from database.db_utils import (
    build_psycopg_connect_kwargs,
    normalize_psycopg_url,
)


def test_normalize_urls_for_sqlalchemy_and_psycopg() -> None:
    raw_pg = "postgres://user:pass@db.example.supabase.co:5432/postgres"
    raw_pg_std = "postgresql://user:pass@db.example.supabase.co:5432/postgres"
    raw_sa = "postgresql+psycopg://user:pass@db.example.supabase.co:5432/postgres"

    assert normalize_sqlalchemy_url(raw_pg) == raw_sa
    assert normalize_sqlalchemy_url(raw_pg_std) == raw_sa
    assert normalize_sqlalchemy_url(raw_sa) == raw_sa

    assert normalize_psycopg_url(raw_pg) == raw_pg_std
    assert normalize_psycopg_url(raw_pg_std) == raw_pg_std
    assert normalize_psycopg_url(raw_sa) == raw_pg_std


def test_supabase_connect_args_and_pooler_detection() -> None:
    local_url = "postgresql://mtgranking:mtgranking@localhost:5432/mtgranking"
    direct_supabase = "postgresql://postgres:secret@db.abcdefghijkl.supabase.co:5432/postgres"
    pooler_supabase = (
        "postgres://postgres.abcdefghijkl:secret@aws-0-eu-central-1.pooler.supabase.com:6543/postgres"
    )
    explicit_ssl_disable = (
        "postgresql://postgres:secret@db.abcdefghijkl.supabase.co:5432/postgres?sslmode=disable"
    )
    pooler_explicit_ssl = (
        "postgresql://postgres:secret@aws-0-eu-central-1.pooler.supabase.com:6543/postgres"
        "?SSLMODE=verify-full"
    )

    assert is_supabase_host("db.abcdefghijkl.supabase.co") is True
    assert is_supabase_host("aws-0-eu-central-1.pooler.supabase.com") is True
    assert is_supabase_host("localhost") is False

    assert is_supabase_pooler_url(local_url) is False
    assert is_supabase_pooler_url(direct_supabase) is False
    assert is_supabase_pooler_url(pooler_supabase) is True

    assert build_db_connect_args(local_url) == {}
    assert build_db_connect_args(direct_supabase) == {"sslmode": "require"}
    assert build_db_connect_args(pooler_supabase) == {
        "sslmode": "require",
        "prepare_threshold": None,
    }
    assert build_db_connect_args(explicit_ssl_disable) == {}
    assert build_db_connect_args(pooler_explicit_ssl) == {"prepare_threshold": None}

    assert build_psycopg_connect_kwargs(local_url) == {}
    assert build_psycopg_connect_kwargs(direct_supabase) == {"sslmode": "require"}
    assert build_psycopg_connect_kwargs(pooler_supabase) == {
        "sslmode": "require",
        "prepare_threshold": None,
    }
    assert build_psycopg_connect_kwargs(explicit_ssl_disable) == {}


def test_health_routes_return_expected_shape(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "")
    get_settings.cache_clear()
    try:
        app = create_app()
        client = TestClient(app)
        assert check_db_connection("") == "unconfigured"

        for path in ("/health", "/api/health"):
            res = client.get(path)
            assert res.status_code == 200
            payload = res.json()
            assert payload["status"] == "ok"
            assert isinstance(payload["version"], str) and payload["version"]
            assert payload["database"] == "unconfigured"
    finally:
        get_settings.cache_clear()


def test_cors_preflight_honors_frontend_origin(monkeypatch: pytest.MonkeyPatch) -> None:
    vercel_origin = "https://mtgranking.vercel.app"
    monkeypatch.setenv("FRONTEND_ORIGIN", vercel_origin)
    get_settings.cache_clear()
    try:
        app = create_app()
        client = TestClient(app)

        preflight = client.options(
            "/api/v1/samples",
            headers={
                "Origin": vercel_origin,
                "Access-Control-Request-Method": "GET",
            },
        )
        assert preflight.status_code == 200
        assert preflight.headers.get("access-control-allow-origin") == vercel_origin
    finally:
        get_settings.cache_clear()

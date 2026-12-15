"""SQLAlchemy 2.0 database connectivity using psycopg v3."""

from __future__ import annotations

import logging
from collections.abc import Iterator
from typing import Any
from urllib.parse import parse_qs, urlsplit

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings

logger = logging.getLogger("mtgranking.db")

_cached_url: str | None = None
_cached_engine: Engine | None = None


def normalize_sqlalchemy_url(database_url: str) -> str:
    """Ensure standard PostgreSQL URLs use the psycopg v3 SQLAlchemy dialect."""
    url = database_url.strip()
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


def is_supabase_host(hostname: str | None) -> bool:
    """Return True when ``hostname`` targets a managed Supabase Postgres endpoint."""
    if not hostname:
        return False
    normalized = hostname.strip().lower().rstrip(".")
    return normalized.endswith((".supabase.co", ".supabase.com"))


def _safe_port(parsed_url: Any) -> int | None:
    try:
        return parsed_url.port
    except ValueError:
        return None


def is_supabase_pooler_url(database_url: str) -> bool:
    """Return True when the URL targets Supabase's Supavisor transaction pooler."""
    parsed = urlsplit(database_url.strip())
    hostname = (parsed.hostname or "").strip().lower().rstrip(".")
    return hostname.endswith(".pooler.supabase.com") or (
        is_supabase_host(hostname) and _safe_port(parsed) == 6543
    )


def build_db_connect_args(database_url: str) -> dict[str, Any]:
    """Build SQLAlchemy/psycopg ``connect_args`` for Supabase SSL and pooler compatibility."""
    parsed = urlsplit(database_url.strip())
    query_keys = {key.lower() for key in parse_qs(parsed.query)}
    connect_args: dict[str, Any] = {}

    if is_supabase_host(parsed.hostname) and "sslmode" not in query_keys:
        connect_args["sslmode"] = "require"

    if is_supabase_pooler_url(database_url):
        # psycopg v3 prepared statements must be disabled behind Supavisor transaction pooling.
        connect_args["prepare_threshold"] = None

    return connect_args


def get_engine(database_url: str | None = None) -> Engine | None:
    """Return a SQLAlchemy Engine for the configured database URL, or None if unconfigured."""
    global _cached_url, _cached_engine
    raw_url = (database_url if database_url is not None else get_settings().database_url).strip()
    if not raw_url:
        return None

    normalized = normalize_sqlalchemy_url(raw_url)
    if _cached_engine is not None and _cached_url == normalized:
        return _cached_engine

    _cached_engine = create_engine(
        normalized,
        pool_pre_ping=True,
        pool_recycle=300,
        connect_args=build_db_connect_args(raw_url),
        future=True,
    )
    _cached_url = normalized
    return _cached_engine


def get_session_factory(database_url: str | None = None) -> sessionmaker[Session] | None:
    """Create a SQLAlchemy sessionmaker bound to the active engine."""
    engine = get_engine(database_url)
    if engine is None:
        return None
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """FastAPI dependency yielding a SQLAlchemy session when configured."""
    factory = get_session_factory()
    if factory is None:
        raise RuntimeError("DATABASE_URL is not configured.")
    session = factory()
    try:
        yield session
    finally:
        session.close()


def check_db_connection(database_url: str | None = None) -> str:
    """Probe PostgreSQL connectivity and return 'connected', 'unconfigured', or 'unavailable'."""
    engine = get_engine(database_url)
    if engine is None:
        return "unconfigured"
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return "connected"
    except SQLAlchemyError as exc:
        logger.warning("Database health check failed: %s", exc)
        return "unavailable"

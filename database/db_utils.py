"""PostgreSQL / Supabase connection URL helpers for standalone database scripts."""

from __future__ import annotations

from typing import Any
from urllib.parse import parse_qs, urlsplit


def normalize_psycopg_url(database_url: str) -> str:
    """Normalize PostgreSQL URL prefixes for direct ``psycopg.connect()`` calls."""
    url = database_url.strip()
    if url.startswith("postgres://"):
        return "postgresql://" + url[len("postgres://") :]
    if url.startswith("postgresql+psycopg://"):
        return "postgresql://" + url[len("postgresql+psycopg://") :]
    return url


def is_supabase_host(hostname: str | None) -> bool:
    """Return True when ``hostname`` points to a Supabase-hosted Postgres instance."""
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


def build_psycopg_connect_kwargs(database_url: str) -> dict[str, Any]:
    """Return extra keyword arguments for ``psycopg.connect`` (Supabase SSL & pooler safety)."""
    parsed = urlsplit(database_url.strip())
    query_keys = {key.lower() for key in parse_qs(parsed.query)}
    connect_kwargs: dict[str, Any] = {}

    if is_supabase_host(parsed.hostname) and "sslmode" not in query_keys:
        connect_kwargs["sslmode"] = "require"

    if is_supabase_pooler_url(database_url):
        # psycopg v3 server-side prepared statements conflict with Supavisor transaction pooling.
        connect_kwargs["prepare_threshold"] = None

    return connect_kwargs

"""Apply SQL schema migrations to PostgreSQL in deterministic version order."""

from __future__ import annotations

import argparse
import logging
import os
from pathlib import Path

import psycopg

try:
    from database.db_utils import build_psycopg_connect_kwargs, normalize_psycopg_url
except ImportError:  # pragma: no cover - direct script execution (`python database/migrate.py`)
    from db_utils import build_psycopg_connect_kwargs, normalize_psycopg_url

DEFAULT_MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"
logger = logging.getLogger("mtgranking.migrate")

ENSURE_MIGRATIONS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS schema_migrations (
    version TEXT PRIMARY KEY,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
"""


def apply_migrations(
    database_url: str,
    migrations_dir: Path | None = None,
) -> list[str]:
    """Apply all unapplied *.sql migrations and return newly applied version names."""
    target_dir = Path(migrations_dir) if migrations_dir is not None else DEFAULT_MIGRATIONS_DIR
    if not target_dir.is_dir():
        raise FileNotFoundError(f"Migrations directory does not exist: {target_dir}")

    migration_files = sorted(target_dir.glob("*.sql"))
    applied_now: list[str] = []

    psycopg_url = normalize_psycopg_url(database_url)
    connect_kwargs = build_psycopg_connect_kwargs(database_url)

    with psycopg.connect(psycopg_url, **connect_kwargs) as conn:
        with conn.transaction():
            conn.execute(ENSURE_MIGRATIONS_TABLE_SQL)

        with conn.cursor() as cur:
            cur.execute("SELECT version FROM schema_migrations")
            already_applied = {row[0] for row in cur.fetchall()}

        skipped_count = 0
        for sql_file in migration_files:
            version = sql_file.name
            if version in already_applied:
                skipped_count += 1
                logger.debug("Skipping already applied migration %s", version)
                continue

            sql_text = sql_file.read_text(encoding="utf-8")
            logger.info("Applying migration %s...", version)
            with conn.transaction():
                conn.execute(sql_text)
                conn.execute(
                    "INSERT INTO schema_migrations (version) VALUES (%s)",
                    (version,),
                )
            applied_now.append(version)

        logger.info(
            "Migration run complete: %d applied, %d already up-to-date.",
            len(applied_now),
            skipped_count,
        )

    return applied_now


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Apply MTGRanking PostgreSQL migrations.")
    parser.add_argument(
        "--database-url",
        default=os.environ.get("DATABASE_URL"),
        help="PostgreSQL connection URL (defaults to DATABASE_URL env var).",
    )
    parser.add_argument(
        "--migrations-dir",
        type=Path,
        default=DEFAULT_MIGRATIONS_DIR,
        help="Directory containing ordered *.sql migration files.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    parser = _build_parser()
    args = parser.parse_args(argv)

    if not args.database_url:
        parser.error("DATABASE_URL must be provided via --database-url or environment variable.")

    applied = apply_migrations(
        database_url=args.database_url,
        migrations_dir=args.migrations_dir,
    )
    print(f"Applied {len(applied)} migration(s): {applied}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

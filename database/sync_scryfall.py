"""Streaming Scryfall bulk-data ingestion script for PostgreSQL.

Queries Scryfall's /bulk-data API dynamically (or reads local .jsonl.gz / .json files
for offline development), expands oracle_tags parent hierarchies, normalizes DFCs,
and upserts cards, tag definitions, and sync metadata in batches.
"""

from __future__ import annotations

import argparse
import codecs
import json
import logging
import os
import sys
import zlib
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

import httpx
import psycopg
from psycopg.types.json import Jsonb

try:
    from database.db_utils import build_psycopg_connect_kwargs, normalize_psycopg_url
except ImportError:  # pragma: no cover - direct script execution (`python database/sync_scryfall.py`)
    from db_utils import build_psycopg_connect_kwargs, normalize_psycopg_url

if TYPE_CHECKING:
    from app.card_intel.oracle_tags import TagHierarchy

SCRYFALL_BULK_DATA_URL = "https://api.scryfall.com/bulk-data"
DEFAULT_USER_AGENT = "MTGRanking/0.1 (+https://github.com/NoBodyEpic15/MTGRanking)"

logger = logging.getLogger("mtgranking.sync_scryfall")


def _ensure_project_paths() -> None:
    """Allow running directly as `python database/sync_scryfall.py` without pip-installing."""
    repo_root = Path(__file__).resolve().parent.parent
    engine_dir = repo_root / "engine"
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))
    if str(engine_dir) not in sys.path:
        sys.path.insert(0, str(engine_dir))


@dataclass(slots=True)
class SyncResult:
    """Summary metrics returned by `run_sync`."""

    cards_seen: int
    cards_upserted: int
    cards_skipped: int
    tag_definitions_loaded: int
    tagged_cards: int
    tags_loaded: bool
    dry_run: bool


def _scryfall_headers() -> dict[str, str]:
    user_agent = os.environ.get("SCRYFALL_USER_AGENT") or DEFAULT_USER_AGENT
    return {
        "User-Agent": user_agent,
        "Accept": "application/json",
    }


def fetch_bulk_manifest(client: httpx.Client) -> dict[str, dict[str, Any]]:
    """Fetch Scryfall bulk-data catalog keyed by `type` (e.g. `oracle_cards`, `oracle_tags`)."""
    response = client.get(SCRYFALL_BULK_DATA_URL, headers=_scryfall_headers(), timeout=30.0)
    response.raise_for_status()
    payload = response.json()
    items = payload.get("data") or []
    return {
        item["type"]: item
        for item in items
        if isinstance(item, dict) and isinstance(item.get("type"), str)
    }


def resolve_bulk_download_uri(entry: dict[str, Any]) -> str:
    """Return Scryfall's JSONL/JSON download URI (handling 2026 `jsonl_download_uri`)."""
    uri = entry.get("jsonl_download_uri") or entry.get("download_uri")
    if not isinstance(uri, str) or not uri:
        raise ValueError(f"Bulk data entry {entry.get('type')!r} has no download URI: {entry}")
    return uri


def iter_decompressed_chunks(byte_iter: Iterator[bytes]) -> Iterator[bytes]:
    """Stream raw or gzip-compressed byte chunks without buffering the entire file."""
    probe = bytearray()
    is_gzip: bool | None = None
    decompressor: zlib._Decompress | None = None

    for raw_chunk in byte_iter:
        if not raw_chunk:
            continue

        if is_gzip is None:
            probe.extend(raw_chunk)
            if len(probe) < 2:
                continue
            is_gzip = probe[:2] == b"\x1f\x8b"
            chunk = bytes(probe)
            probe.clear()
            if is_gzip:
                decompressor = zlib.decompressobj(16 + zlib.MAX_WBITS)
        else:
            chunk = raw_chunk

        if is_gzip:
            assert decompressor is not None
            pending = chunk
            while pending:
                out = decompressor.decompress(pending)
                if out:
                    yield out
                if decompressor.eof:
                    leftover = decompressor.unused_data
                    decompressor = zlib.decompressobj(16 + zlib.MAX_WBITS)
                    pending = leftover
                else:
                    pending = b""
        else:
            yield chunk

    if is_gzip is None and probe:
        yield bytes(probe)
    elif is_gzip and decompressor is not None:
        tail = decompressor.flush()
        if tail:
            yield tail


def iter_json_records_from_chunks(byte_chunks: Iterator[bytes]) -> Iterator[dict[str, Any]]:
    """Incrementally parse either JSONL lines or a top-level JSON array from UTF-8 byte chunks."""
    decoder_utf8 = codecs.getincrementaldecoder("utf-8")()
    json_decoder = json.JSONDecoder()

    mode: str | None = None  # "array" or "jsonl"
    array_closed = False
    buffer = ""
    pos = 0

    def _consume_array_records(eof: bool) -> Iterator[dict[str, Any]]:
        nonlocal buffer, pos, array_closed
        while True:
            while pos < len(buffer) and buffer[pos].isspace():
                pos += 1
            if pos >= len(buffer):
                if eof:
                    raise json.JSONDecodeError("Unexpected EOF inside JSON array", buffer, pos)
                return

            ch = buffer[pos]
            if ch == "]":
                array_closed = True
                buffer = ""
                pos = 0
                return
            if ch == ",":
                pos += 1
                continue

            try:
                obj, end_pos = json_decoder.raw_decode(buffer, pos)
            except json.JSONDecodeError:
                if eof:
                    raise
                return

            if isinstance(obj, dict):
                yield obj
            buffer = buffer[end_pos:]
            pos = 0

    for raw_bytes in byte_chunks:
        text = decoder_utf8.decode(raw_bytes, final=False)
        if not text:
            continue

        if mode is None:
            buffer += text
            stripped = buffer.lstrip()
            if not stripped:
                continue
            if stripped[0] == "[":
                mode = "array"
                idx = buffer.find("[")
                buffer = buffer[idx + 1 :]
                pos = 0
                yield from _consume_array_records(eof=False)
                continue
            mode = "jsonl"
        elif mode == "array":
            if array_closed:
                continue
            buffer += text
            yield from _consume_array_records(eof=False)
            continue
        else:
            buffer += text

        # JSONL line-by-line streaming
        while "\n" in buffer:
            line, buffer = buffer.split("\n", 1)
            stripped_line = line.strip()
            if stripped_line:
                obj = json.loads(stripped_line)
                if isinstance(obj, dict):
                    yield obj

    # Finalize UTF-8 decoder at EOF
    tail_text = decoder_utf8.decode(b"", final=True)
    if tail_text:
        buffer += tail_text

    if mode is None:
        stripped = buffer.lstrip()
        if not stripped:
            return
        if stripped[0] == "[":
            mode = "array"
            idx = buffer.find("[")
            buffer = buffer[idx + 1 :]
            pos = 0
        else:
            mode = "jsonl"

    if mode == "array":
        if not array_closed:
            yield from _consume_array_records(eof=True)
    else:
        while "\n" in buffer:
            line, buffer = buffer.split("\n", 1)
            stripped_line = line.strip()
            if stripped_line:
                obj = json.loads(stripped_line)
                if isinstance(obj, dict):
                    yield obj
        if buffer.strip():
            obj = json.loads(buffer.strip())
            if isinstance(obj, dict):
                yield obj


def iter_local_records(path: Path, chunk_size: int = 65536) -> Iterator[dict[str, Any]]:
    """Stream JSON/JSONL (raw or .gz) records from a local file path."""

    def _read_chunks() -> Iterator[bytes]:
        with path.open("rb") as fh:
            while True:
                chunk = fh.read(chunk_size)
                if not chunk:
                    break
                yield chunk

    yield from iter_json_records_from_chunks(iter_decompressed_chunks(_read_chunks()))


def iter_remote_records(
    client: httpx.Client,
    url: str,
    chunk_size: int = 65536,
) -> Iterator[dict[str, Any]]:
    """Stream JSON/JSONL (raw or .gz) records over HTTP without storing the file on disk."""
    with client.stream(
        "GET",
        url,
        headers=_scryfall_headers(),
        follow_redirects=True,
        timeout=120.0,
    ) as response:
        response.raise_for_status()
        yield from iter_json_records_from_chunks(
            iter_decompressed_chunks(response.iter_bytes(chunk_size=chunk_size))
        )


def _upsert_tag_definitions(
    conn: psycopg.Connection[Any],
    hierarchy: TagHierarchy,
    batch_size: int,
) -> None:
    sql = """
    INSERT INTO oracle_tag_definitions (
        tag_id, slug, label, description, parent_ids, child_ids, aliases, updated_at
    )
    VALUES (%s, %s, %s, %s, %s::uuid[], %s::uuid[], %s, NOW())
    ON CONFLICT (tag_id) DO UPDATE SET
        slug = EXCLUDED.slug,
        label = EXCLUDED.label,
        description = EXCLUDED.description,
        parent_ids = EXCLUDED.parent_ids,
        child_ids = EXCLUDED.child_ids,
        aliases = EXCLUDED.aliases,
        updated_at = NOW();
    """
    rows: list[tuple[Any, ...]] = []
    with conn.cursor() as cur:
        for defn in hierarchy.definitions.values():
            rows.append(
                (
                    defn.tag_id,
                    defn.slug,
                    defn.label,
                    defn.description,
                    defn.parent_ids,
                    defn.child_ids,
                    defn.aliases,
                )
            )
            if len(rows) >= batch_size:
                cur.executemany(sql, rows)
                rows.clear()
        if rows:
            cur.executemany(sql, rows)


def _flush_card_batch(
    conn: psycopg.Connection[Any],
    batch: dict[str, dict[str, Any]],
    tags_loaded: bool,
) -> int:
    if not batch:
        return 0

    tags_update_clause = (
        "oracle_tags = EXCLUDED.oracle_tags,"
        if tags_loaded
        else (
            "oracle_tags = CASE "
            "WHEN cardinality(cards.oracle_tags) > 0 THEN cards.oracle_tags "
            "ELSE EXCLUDED.oracle_tags END,"
        )
    )

    sql = f"""
    INSERT INTO cards (
        oracle_id, name, name_normalized, front_face_name, layout,
        mana_cost, cmc, type_line, oracle_text,
        colors, color_identity, keywords, legalities,
        edhrec_rank, prices, image_uris, card_faces, oracle_tags, updated_at
    )
    VALUES (
        %s, %s, %s, %s, %s,
        %s, %s, %s, %s,
        %s, %s, %s, %s,
        %s, %s, %s, %s, %s, NOW()
    )
    ON CONFLICT (oracle_id) DO UPDATE SET
        name = EXCLUDED.name,
        name_normalized = EXCLUDED.name_normalized,
        front_face_name = EXCLUDED.front_face_name,
        layout = EXCLUDED.layout,
        mana_cost = EXCLUDED.mana_cost,
        cmc = EXCLUDED.cmc,
        type_line = EXCLUDED.type_line,
        oracle_text = EXCLUDED.oracle_text,
        colors = EXCLUDED.colors,
        color_identity = EXCLUDED.color_identity,
        keywords = EXCLUDED.keywords,
        legalities = EXCLUDED.legalities,
        edhrec_rank = EXCLUDED.edhrec_rank,
        prices = EXCLUDED.prices,
        image_uris = EXCLUDED.image_uris,
        card_faces = EXCLUDED.card_faces,
        {tags_update_clause}
        updated_at = NOW();
    """

    rows = [
        (
            card["oracle_id"],
            card["name"],
            card["name_normalized"],
            card["front_face_name"],
            card["layout"],
            card["mana_cost"],
            card["cmc"],
            card["type_line"],
            card["oracle_text"],
            card["colors"],
            card["color_identity"],
            card["keywords"],
            Jsonb(card["legalities"]),
            card["edhrec_rank"],
            Jsonb(card["prices"]),
            Jsonb(card["image_uris"]),
            Jsonb(card["card_faces"]),
            card["oracle_tags"],
        )
        for card in batch.values()
    ]

    with conn.cursor() as cur:
        cur.executemany(sql, rows)

    flushed = len(rows)
    batch.clear()
    return flushed


def _record_sync_metadata(
    conn: psycopg.Connection[Any],
    source_type: str,
    bulk_id: str | None,
    remote_updated_at: str | None,
    records_processed: int,
    status: str,
    notes: str | None = None,
) -> None:
    sql = """
    INSERT INTO sync_metadata (
        source_type, bulk_id, remote_updated_at, last_synced_at, records_processed, status, notes
    )
    VALUES (%s, %s::uuid, %s::timestamptz, NOW(), %s, %s, %s)
    ON CONFLICT (source_type) DO UPDATE SET
        bulk_id = EXCLUDED.bulk_id,
        remote_updated_at = EXCLUDED.remote_updated_at,
        last_synced_at = NOW(),
        records_processed = EXCLUDED.records_processed,
        status = EXCLUDED.status,
        notes = EXCLUDED.notes;
    """
    with conn.cursor() as cur:
        cur.execute(
            sql,
            (source_type, bulk_id, remote_updated_at, records_processed, status, notes),
        )


def run_sync(
    database_url: str | None = None,
    *,
    local_file: Path | None = None,
    local_tags_file: Path | None = None,
    with_remote_tags: bool = False,
    skip_tags: bool = False,
    batch_size: int = 1000,
    limit: int | None = None,
    dry_run: bool = False,
    do_apply_migrations: bool = False,
) -> SyncResult:
    """Stream Scryfall oracle_tags and oracle_cards and upsert them into PostgreSQL."""
    _ensure_project_paths()
    from app.card_intel.oracle_tags import TagHierarchy, apply_canonical_role_tags
    from app.card_intel.scryfall_parser import normalize_scryfall_card

    if not dry_run and not database_url:
        raise ValueError("DATABASE_URL is required unless --dry-run is set.")

    if do_apply_migrations and not dry_run and database_url:
        from database.migrate import apply_migrations

        apply_migrations(database_url)

    hierarchy = TagHierarchy()
    tags_loaded = False
    tags_meta: dict[str, Any] = {}
    cards_meta: dict[str, Any] = {}

    need_remote_manifest = local_file is None or (with_remote_tags and not skip_tags)

    with httpx.Client() as client:
        manifest: dict[str, dict[str, Any]] = {}
        if need_remote_manifest:
            logger.info("Fetching Scryfall bulk-data manifest from %s", SCRYFALL_BULK_DATA_URL)
            manifest = fetch_bulk_manifest(client)

        if not skip_tags:
            if local_tags_file is not None:
                logger.info("Loading oracle_tags from local file: %s", local_tags_file)
                for raw_tag in iter_local_records(local_tags_file):
                    hierarchy.add_tag_object(raw_tag)
                tags_loaded = True
            elif local_file is None or with_remote_tags:
                tags_entry = manifest.get("oracle_tags")
                if tags_entry is None:
                    raise RuntimeError("Scryfall bulk manifest did not contain 'oracle_tags'.")
                tags_meta = tags_entry
                tags_uri = resolve_bulk_download_uri(tags_entry)
                logger.info("Streaming oracle_tags from %s", tags_uri)
                for raw_tag in iter_remote_records(client, tags_uri):
                    hierarchy.add_tag_object(raw_tag)
                tags_loaded = True
            else:
                logger.info(
                    "Local file mode: skipping remote oracle_tags "
                    "(pass --local-tags-file or --with-remote-tags to load tags)."
                )

        if tags_loaded:
            logger.info(
                "Loaded %d oracle tag definitions covering %d oracle IDs.",
                len(hierarchy.definitions),
                len(hierarchy.oracle_to_tag_ids),
            )

        if local_file is not None:
            logger.info("Streaming oracle_cards from local file: %s", local_file)
            card_stream = iter_local_records(local_file)
        else:
            cards_entry = manifest.get("oracle_cards")
            if cards_entry is None:
                raise RuntimeError("Scryfall bulk manifest did not contain 'oracle_cards'.")
            cards_meta = cards_entry
            cards_uri = resolve_bulk_download_uri(cards_entry)
            logger.info("Streaming oracle_cards from %s", cards_uri)
            card_stream = iter_remote_records(client, cards_uri)

        cards_seen = 0
        cards_upserted = 0
        cards_skipped = 0
        tagged_cards = 0
        batch: dict[str, dict[str, Any]] = {}

        if dry_run:
            for raw_card in card_stream:
                cards_seen += 1
                card = normalize_scryfall_card(raw_card)
                if card is None:
                    cards_skipped += 1
                    continue
                direct_tags = (
                    hierarchy.tags_for_oracle_id(card["oracle_id"]) if tags_loaded else []
                )
                card["oracle_tags"] = apply_canonical_role_tags(direct_tags, card)
                if card["oracle_tags"]:
                    tagged_cards += 1
                batch[card["oracle_id"]] = card
                if len(batch) >= batch_size:
                    cards_upserted += len(batch)
                    batch.clear()
                if limit is not None and (cards_upserted + len(batch)) >= limit:
                    break
            if batch:
                cards_upserted += len(batch)
                batch.clear()
        else:
            assert database_url is not None
            psycopg_url = normalize_psycopg_url(database_url)
            connect_kwargs = build_psycopg_connect_kwargs(database_url)
            with psycopg.connect(psycopg_url, **connect_kwargs) as conn:
                if tags_loaded and hierarchy.definitions:
                    with conn.transaction():
                        _upsert_tag_definitions(conn, hierarchy, batch_size=batch_size)
                        _record_sync_metadata(
                            conn,
                            source_type="oracle_tags",
                            bulk_id=tags_meta.get("id"),
                            remote_updated_at=tags_meta.get("updated_at"),
                            records_processed=len(hierarchy.definitions),
                            status="success",
                            notes=(
                                f"local:{local_tags_file}"
                                if local_tags_file is not None
                                else "remote"
                            ),
                        )

                for raw_card in card_stream:
                    cards_seen += 1
                    card = normalize_scryfall_card(raw_card)
                    if card is None:
                        cards_skipped += 1
                        continue
                    direct_tags = (
                        hierarchy.tags_for_oracle_id(card["oracle_id"]) if tags_loaded else []
                    )
                    card["oracle_tags"] = apply_canonical_role_tags(direct_tags, card)
                    if card["oracle_tags"]:
                        tagged_cards += 1

                    batch[card["oracle_id"]] = card
                    if len(batch) >= batch_size:
                        with conn.transaction():
                            cards_upserted += _flush_card_batch(
                                conn, batch, tags_loaded=tags_loaded
                            )
                        logger.info("Upserted %d cards so far...", cards_upserted)

                    if limit is not None and (cards_upserted + len(batch)) >= limit:
                        break

                if batch:
                    with conn.transaction():
                        cards_upserted += _flush_card_batch(
                            conn, batch, tags_loaded=tags_loaded
                        )

                with conn.transaction():
                    _record_sync_metadata(
                        conn,
                        source_type="oracle_cards",
                        bulk_id=cards_meta.get("id"),
                        remote_updated_at=cards_meta.get("updated_at"),
                        records_processed=cards_upserted,
                        status="success",
                        notes=f"local:{local_file}" if local_file is not None else "remote",
                    )

    result = SyncResult(
        cards_seen=cards_seen,
        cards_upserted=cards_upserted,
        cards_skipped=cards_skipped,
        tag_definitions_loaded=len(hierarchy.definitions),
        tagged_cards=tagged_cards,
        tags_loaded=tags_loaded,
        dry_run=dry_run,
    )
    logger.info("Scryfall sync complete: %s", result)
    return result


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Stream Scryfall oracle_cards and oracle_tags into PostgreSQL."
    )
    parser.add_argument(
        "--database-url",
        default=os.environ.get("DATABASE_URL"),
        help="PostgreSQL connection string (defaults to DATABASE_URL env var).",
    )
    parser.add_argument(
        "--local-file",
        type=Path,
        default=None,
        help="Seed oracle_cards from a local .jsonl.gz, .jsonl, .json.gz, or .json file.",
    )
    parser.add_argument(
        "--local-tags-file",
        type=Path,
        default=None,
        help="Seed oracle_tags from a local .jsonl.gz, .jsonl, .json.gz, or .json file.",
    )
    parser.add_argument(
        "--with-remote-tags",
        action="store_true",
        help="Also fetch remote Scryfall oracle_tags when --local-file is specified.",
    )
    parser.add_argument(
        "--skip-tags",
        action="store_true",
        help="Skip fetching/applying oracle_tags during this run.",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=1000,
        help="PostgreSQL upsert batch size (default: 1000).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Optional cap on number of cards processed (useful for smoke tests).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Stream and normalize cards without connecting to PostgreSQL.",
    )
    parser.add_argument(
        "--apply-migrations",
        action="store_true",
        help="Apply SQL migrations in database/migrations before syncing.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    parser = _build_parser()
    args = parser.parse_args(argv)

    if not args.dry_run and not args.database_url:
        parser.error("DATABASE_URL must be provided via --database-url, env var, or use --dry-run.")

    result = run_sync(
        database_url=args.database_url,
        local_file=args.local_file,
        local_tags_file=args.local_tags_file,
        with_remote_tags=args.with_remote_tags,
        skip_tags=args.skip_tags,
        batch_size=args.batch_size,
        limit=args.limit,
        dry_run=args.dry_run,
        do_apply_migrations=args.apply_migrations,
    )
    print(
        f"Synced {result.cards_upserted} cards "
        f"(seen={result.cards_seen}, skipped={result.cards_skipped}, "
        f"tagged={result.tagged_cards}, tag_defs={result.tag_definitions_loaded}, "
        f"dry_run={result.dry_run})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

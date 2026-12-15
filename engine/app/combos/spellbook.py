"""Commander Spellbook combo lookup client and PostgreSQL TTL cache."""

from __future__ import annotations

import hashlib
import json
import logging
from collections.abc import Sequence
from typing import Any

import httpx
import psycopg
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

from app.card_intel.scryfall_parser import normalize_card_name
from app.config import get_settings

logger = logging.getLogger("mtgranking.combos")


class SpellbookLookupError(Exception):
    """Raised when querying the Commander Spellbook backend fails."""

    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class ComboPiece(BaseModel):
    """Individual card participating in a Commander Spellbook combo."""

    name: str
    oracle_id: str | None = None
    quantity: int = 1
    must_be_commander: bool = False
    is_in_deck: bool = True
    is_commander: bool = False
    image_uri: str | None = None


class ComboEntry(BaseModel):
    """Normalized Commander Spellbook combo (exact or near-combo)."""

    id: str
    piece_count: int
    pieces: list[ComboPiece] = Field(default_factory=list)
    template_requirements: list[str] = Field(default_factory=list)
    missing_cards: list[str] = Field(default_factory=list)
    uses_commander: bool = False
    identity: str = ""
    mana_needed: str = ""
    prerequisites: list[str] = Field(default_factory=list)
    description: str = ""
    produces: list[str] = Field(default_factory=list)
    bracket_tag: str | None = None
    popularity: int | None = None
    salt: float | None = None


class ComboLookupRequest(BaseModel):
    """API request payload for `POST /api/v1/combos`."""

    commanders: list[str] = Field(default_factory=list)
    mainboard: list[str] = Field(default_factory=list)
    bypass_cache: bool = False


class ComboLookupResponse(BaseModel):
    """Grouped Commander Spellbook combo report."""

    deck_hash: str
    cached: bool = False
    total_exact_combos: int = 0
    total_near_combos: int = 0
    commander_combo_count: int = 0
    two_card_combos: list[ComboEntry] = Field(default_factory=list)
    three_card_combos: list[ComboEntry] = Field(default_factory=list)
    four_plus_card_combos: list[ComboEntry] = Field(default_factory=list)
    near_combos: list[ComboEntry] = Field(default_factory=list)


def compute_deck_hash(
    mainboard: Sequence[str],
    commanders: Sequence[str] = (),
) -> str:
    """Compute a deterministic SHA-256 hash of a sorted canonical Commander decklist."""
    canonical = {
        "commanders": sorted(
            {normalize_card_name(name) for name in commanders if normalize_card_name(name)}
        ),
        "mainboard": sorted(
            {normalize_card_name(name) for name in mainboard if normalize_card_name(name)}
        ),
    }
    serialized = json.dumps(canonical, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _split_prerequisites(raw_combo: dict[str, Any]) -> list[str]:
    prereqs: list[str] = []
    for field_name in ("easyPrerequisites", "notablePrerequisites"):
        raw_text = raw_combo.get(field_name)
        if isinstance(raw_text, str) and raw_text.strip():
            for line in raw_text.splitlines():
                cleaned = line.strip()
                if cleaned:
                    prereqs.append(cleaned)
    return prereqs


def _extract_template_requirements(raw_combo: dict[str, Any]) -> list[str]:
    reqs: list[str] = []
    for req in raw_combo.get("requires") or []:
        if not isinstance(req, dict):
            continue
        template = req.get("template")
        if isinstance(template, dict) and isinstance(template.get("name"), str):
            reqs.append(template["name"].strip())
        elif isinstance(req.get("name"), str):
            reqs.append(req["name"].strip())
    return reqs


def _extract_produces(raw_combo: dict[str, Any]) -> list[str]:
    results: list[str] = []
    for prod in raw_combo.get("produces") or []:
        if isinstance(prod, dict):
            feature = prod.get("feature")
            if isinstance(feature, dict) and isinstance(feature.get("name"), str):
                results.append(feature["name"].strip())
            elif isinstance(prod.get("name"), str):
                results.append(prod["name"].strip())
        elif isinstance(prod, str) and prod.strip():
            results.append(prod.strip())
    return results


def _parse_combo_entry(
    raw_combo: dict[str, Any],
    *,
    deck_norms: set[str],
    commander_norms: set[str],
) -> ComboEntry:
    pieces: list[ComboPiece] = []
    missing_cards: list[str] = []
    uses_commander = False

    for use in raw_combo.get("uses") or []:
        if not isinstance(use, dict):
            continue
        card_obj = use.get("card") or {}
        if not isinstance(card_obj, dict):
            continue
        name = str(card_obj.get("name") or "").strip()
        if not name:
            continue

        norm_name = normalize_card_name(name)
        is_in_deck = norm_name in deck_norms
        is_commander = norm_name in commander_norms
        if is_commander:
            uses_commander = True
        if not is_in_deck:
            missing_cards.append(name)

        image_uri = (
            card_obj.get("imageUriFrontNormal")
            or card_obj.get("imageUriFrontSmall")
            or card_obj.get("imageUriFrontLarge")
        )
        pieces.append(
            ComboPiece(
                name=name,
                oracle_id=card_obj.get("oracleId"),
                quantity=int(use.get("quantity") or 1),
                must_be_commander=bool(use.get("mustBeCommander", False)),
                is_in_deck=is_in_deck,
                is_commander=is_commander,
                image_uri=image_uri,
            )
        )

    templates = _extract_template_requirements(raw_combo)
    piece_count = len(pieces) + len(templates)

    raw_pop = raw_combo.get("popularity")
    popularity = int(raw_pop) if isinstance(raw_pop, (int, float)) else None
    raw_salt = raw_combo.get("salt")
    salt = float(raw_salt) if isinstance(raw_salt, (int, float)) else None

    return ComboEntry(
        id=str(raw_combo.get("id") or ""),
        piece_count=max(piece_count, len(pieces)),
        pieces=pieces,
        template_requirements=templates,
        missing_cards=missing_cards,
        uses_commander=uses_commander,
        identity=str(raw_combo.get("identity") or ""),
        mana_needed=str(raw_combo.get("manaNeeded") or ""),
        prerequisites=_split_prerequisites(raw_combo),
        description=str(raw_combo.get("description") or ""),
        produces=_extract_produces(raw_combo),
        bracket_tag=raw_combo.get("bracketTag"),
        popularity=popularity,
        salt=salt,
    )


def parse_spellbook_response(
    payload: dict[str, Any],
    *,
    mainboard: Sequence[str],
    commanders: Sequence[str],
    deck_hash: str,
    cached: bool,
    max_near_combos: int = 25,
) -> ComboLookupResponse:
    """Group Commander Spellbook combos by piece count, near-combos, and commander usage."""
    results = payload.get("results") if isinstance(payload.get("results"), dict) else {}

    commander_norms = {normalize_card_name(n) for n in commanders if normalize_card_name(n)}
    deck_norms = commander_norms | {
        normalize_card_name(n) for n in mainboard if normalize_card_name(n)
    }

    two_card: list[ComboEntry] = []
    three_card: list[ComboEntry] = []
    four_plus: list[ComboEntry] = []
    seen_exact_ids: set[str] = set()

    for raw_combo in results.get("included") or []:
        if not isinstance(raw_combo, dict):
            continue
        combo_id = str(raw_combo.get("id") or "")
        if combo_id and combo_id in seen_exact_ids:
            continue
        if combo_id:
            seen_exact_ids.add(combo_id)

        entry = _parse_combo_entry(
            raw_combo,
            deck_norms=deck_norms,
            commander_norms=commander_norms,
        )
        if entry.piece_count <= 2:
            two_card.append(entry)
        elif entry.piece_count == 3:
            three_card.append(entry)
        else:
            four_plus.append(entry)

    near_all: list[ComboEntry] = []
    seen_near_ids: set[str] = set()
    for raw_combo in results.get("almostIncluded") or []:
        if not isinstance(raw_combo, dict):
            continue
        combo_id = str(raw_combo.get("id") or "")
        if combo_id and (combo_id in seen_exact_ids or combo_id in seen_near_ids):
            continue
        entry = _parse_combo_entry(
            raw_combo,
            deck_norms=deck_norms,
            commander_norms=commander_norms,
        )
        is_one_card_away = len(entry.missing_cards) == 1 or (
            len(entry.missing_cards) == 0 and len(entry.template_requirements) == 1
        )
        if not is_one_card_away:
            continue
        if combo_id:
            seen_near_ids.add(combo_id)
        near_all.append(entry)

    def _sort_key(c: ComboEntry) -> tuple[bool, int, str]:
        return (not c.uses_commander, -(c.popularity or 0), c.id)

    two_card.sort(key=_sort_key)
    three_card.sort(key=_sort_key)
    four_plus.sort(key=_sort_key)
    near_all.sort(key=_sort_key)

    exact_all = [*two_card, *three_card, *four_plus]
    commander_combo_count = sum(1 for c in exact_all if c.uses_commander)

    return ComboLookupResponse(
        deck_hash=deck_hash,
        cached=cached,
        total_exact_combos=len(exact_all),
        total_near_combos=len(near_all),
        commander_combo_count=commander_combo_count,
        two_card_combos=two_card,
        three_card_combos=three_card,
        four_plus_card_combos=four_plus,
        near_combos=near_all[:max_near_combos],
    )


class CommanderSpellbookClient:
    """Client for Commander Spellbook `find-my-combos` with PostgreSQL TTL caching."""

    def __init__(
        self,
        *,
        api_url: str | None = None,
        database_url: str | None = None,
        ttl_hours: int | None = None,
        http_client: httpx.Client | None = None,
        max_near_combos: int = 25,
    ) -> None:
        settings = get_settings()
        self.api_url = api_url or settings.commander_spellbook_api_url
        self.database_url = (
            database_url if database_url is not None else settings.database_url
        ).strip()
        self.ttl_hours = ttl_hours if ttl_hours is not None else settings.combo_cache_ttl_hours
        self.http_client = http_client
        self.max_near_combos = max_near_combos

    def _read_cache(self, deck_hash: str) -> dict[str, Any] | None:
        if not self.database_url:
            return None
        sql = """
        SELECT response_payload
        FROM combo_cache
        WHERE deck_hash = %s
          AND expires_at > NOW()
        LIMIT 1;
        """
        try:
            with psycopg.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute(sql, (deck_hash,))
                    row = cur.fetchone()
                    if row and isinstance(row[0], dict):
                        return row[0]
        except psycopg.Error as exc:
            logger.warning("Combo cache read skipped due to DB error: %s", exc)
        return None

    def _write_cache(
        self,
        *,
        deck_hash: str,
        card_count: int,
        commanders: Sequence[str],
        payload: dict[str, Any],
    ) -> None:
        if not self.database_url:
            return
        sql = """
        INSERT INTO combo_cache (
            deck_hash, card_count, commander_names, response_payload, fetched_at, expires_at
        )
        VALUES (%s, %s, %s, %s, NOW(), NOW() + make_interval(hours => %s))
        ON CONFLICT (deck_hash) DO UPDATE SET
            card_count = EXCLUDED.card_count,
            commander_names = EXCLUDED.commander_names,
            response_payload = EXCLUDED.response_payload,
            fetched_at = NOW(),
            expires_at = EXCLUDED.expires_at;
        """
        try:
            with psycopg.connect(self.database_url) as conn:
                with conn.transaction():
                    conn.execute(
                        sql,
                        (
                            deck_hash,
                            card_count,
                            list(commanders),
                            Jsonb(payload),
                            self.ttl_hours,
                        ),
                    )
        except psycopg.Error as exc:
            logger.warning("Combo cache write skipped due to DB error: %s", exc)

    def find_combos(
        self,
        mainboard: Sequence[str],
        commanders: Sequence[str] = (),
        *,
        bypass_cache: bool = False,
    ) -> ComboLookupResponse:
        """Look up exact and near-combos for a deck, utilizing `combo_cache` when available."""
        clean_commanders = sorted({c.strip() for c in commanders if c.strip()})
        clean_mainboard = sorted({c.strip() for c in mainboard if c.strip()})
        deck_hash = compute_deck_hash(clean_mainboard, clean_commanders)

        if not clean_commanders and not clean_mainboard:
            return ComboLookupResponse(deck_hash=deck_hash, cached=False)

        if not bypass_cache:
            cached_payload = self._read_cache(deck_hash)
            if cached_payload is not None:
                return parse_spellbook_response(
                    cached_payload,
                    mainboard=clean_mainboard,
                    commanders=clean_commanders,
                    deck_hash=deck_hash,
                    cached=True,
                    max_near_combos=self.max_near_combos,
                )

        request_body = {
            "main": [{"card": name, "quantity": 1} for name in clean_mainboard],
            "commanders": [{"card": name, "quantity": 1} for name in clean_commanders],
        }

        owns_client = self.http_client is None
        client = self.http_client or httpx.Client(timeout=25.0)
        try:
            response = client.post(
                self.api_url,
                json=request_body,
                headers={"Content-Type": "application/json", "Accept": "application/json"},
            )
            response.raise_for_status()
            raw_payload = response.json()
        except httpx.HTTPStatusError as exc:
            raise SpellbookLookupError(
                f"Commander Spellbook returned HTTP {exc.response.status_code}."
            ) from exc
        except (httpx.HTTPError, ValueError) as exc:
            raise SpellbookLookupError(
                f"Failed to query Commander Spellbook API: {exc}"
            ) from exc
        finally:
            if owns_client:
                client.close()

        self._write_cache(
            deck_hash=deck_hash,
            card_count=len(clean_mainboard) + len(clean_commanders),
            commanders=clean_commanders,
            payload=raw_payload,
        )

        return parse_spellbook_response(
            raw_payload,
            mainboard=clean_mainboard,
            commanders=clean_commanders,
            deck_hash=deck_hash,
            cached=False,
            max_near_combos=self.max_near_combos,
        )

"""Archidekt deck URL importer via https://archidekt.com/api/decks/{id}/."""

from __future__ import annotations

import re
from typing import Any

import httpx

from app.card_intel.scryfall_parser import normalize_card_name
from app.importers.models import DeckImportError, ImportIssue, ParsedDeck, RawDeckEntry

ARCHIDEKT_URL_RE = re.compile(
    r"https?://(?:www\.)?archidekt\.com/decks/(?P<deck_id>\d+)(?:[/?#].*)?$",
    re.IGNORECASE,
)
ARCHIDEKT_API_URL = "https://archidekt.com/api/decks/{deck_id}/"
DEFAULT_USER_AGENT = "MTGRanking/0.1 (+https://github.com/NoBodyEpic15/MTGRanking)"


def is_archidekt_url(value: str) -> bool:
    """Return True if the input looks like an Archidekt deck URL."""
    return ARCHIDEKT_URL_RE.match(value.strip()) is not None


def extract_archidekt_deck_id(url_or_id: str) -> str:
    """Extract numeric deck ID from an Archidekt URL or bare numeric ID."""
    cleaned = url_or_id.strip()
    if cleaned.isdigit():
        return cleaned
    match = ARCHIDEKT_URL_RE.match(cleaned)
    if not match:
        raise DeckImportError(
            code="INVALID_ARCHIDEKT_URL",
            message=f"Could not parse an Archidekt deck ID from: '{url_or_id}'.",
            status_code=400,
            source="archidekt",
        )
    return match.group("deck_id")


def _extract_category_names(raw_categories: Any) -> list[str]:
    if not isinstance(raw_categories, list):
        return []
    names: list[str] = []
    for item in raw_categories:
        if isinstance(item, str) and item.strip():
            names.append(item.strip())
        elif isinstance(item, dict) and isinstance(item.get("name"), str):
            names.append(item["name"].strip())
    return names


def _consolidate_entries(entries: list[RawDeckEntry]) -> list[RawDeckEntry]:
    merged: dict[tuple[str, str], RawDeckEntry] = {}
    for entry in entries:
        key = (entry.section, normalize_card_name(entry.name))
        existing = merged.get(key)
        if existing is None:
            merged[key] = entry.model_copy()
        else:
            existing.quantity += entry.quantity
    return list(merged.values())


def parse_archidekt_payload(
    payload: dict[str, Any],
    *,
    source_url: str | None = None,
) -> ParsedDeck:
    """Convert raw Archidekt JSON deck payload into a ParsedDeck."""
    excluded_categories: set[str] = {"maybeboard", "sideboard"}
    commander_categories: set[str] = {"commander", "commanders"}

    for cat in payload.get("categories") or []:
        if not isinstance(cat, dict):
            continue
        cat_name = str(cat.get("name") or "").strip().lower()
        if not cat_name:
            continue
        if cat.get("includedInDeck") is False:
            excluded_categories.add(cat_name)
        if cat.get("isPremier") and "commander" in cat_name:
            commander_categories.add(cat_name)

    commanders: list[RawDeckEntry] = []
    mainboard: list[RawDeckEntry] = []
    ignored_cards: list[RawDeckEntry] = []
    warnings: list[ImportIssue] = []

    for item in payload.get("cards") or []:
        if not isinstance(item, dict) or item.get("deleted") is True:
            continue

        raw_qty = item.get("quantity")
        quantity = int(raw_qty) if raw_qty is not None else 1
        if quantity <= 0:
            continue

        card_obj = item.get("card") or {}
        oracle_card = card_obj.get("oracleCard") or {}
        card_name = str(
            oracle_card.get("name") or card_obj.get("displayName") or card_obj.get("name") or ""
        ).strip()
        if not card_name:
            continue

        oracle_id_hint = oracle_card.get("uid") or card_obj.get("uid")
        if not isinstance(oracle_id_hint, str) or not oracle_id_hint.strip():
            oracle_id_hint = None

        categories = _extract_category_names(item.get("categories"))
        categories_lower = [c.lower() for c in categories]

        is_excluded = False
        if categories_lower:
            primary = categories_lower[0]
            if primary in excluded_categories or all(
                c in excluded_categories for c in categories_lower
            ):
                is_excluded = True

        if is_excluded:
            section = "maybeboard" if "maybe" in categories_lower[0] else "sideboard"
            ignored_cards.append(
                RawDeckEntry(
                    name=card_name,
                    quantity=quantity,
                    section=section,
                    oracle_id_hint=oracle_id_hint,
                )
            )
            continue

        if any(c in commander_categories for c in categories_lower):
            commanders.append(
                RawDeckEntry(
                    name=card_name,
                    quantity=quantity,
                    section="commander",
                    oracle_id_hint=oracle_id_hint,
                )
            )
        else:
            mainboard.append(
                RawDeckEntry(
                    name=card_name,
                    quantity=quantity,
                    section="mainboard",
                    oracle_id_hint=oracle_id_hint,
                )
            )

    if ignored_cards:
        ignored_count = sum(c.quantity for c in ignored_cards)
        warnings.append(
            ImportIssue(
                code="IGNORED_NON_DECK_CARDS",
                severity="warning",
                message=(
                    f"Excluded {ignored_count} card(s) from Archidekt sideboard/maybeboard "
                    "categories."
                ),
            )
        )

    deck_name = str(payload.get("name") or "").strip() or None
    return ParsedDeck(
        source_type="archidekt",
        source_url=source_url,
        deck_name=deck_name,
        commanders=_consolidate_entries(commanders),
        mainboard=_consolidate_entries(mainboard),
        ignored_cards=_consolidate_entries(ignored_cards),
        parse_warnings=warnings,
    )


def fetch_archidekt_deck(
    url_or_id: str,
    *,
    http_client: httpx.Client | None = None,
) -> ParsedDeck:
    """Fetch a public deck from Archidekt's API and return a ParsedDeck."""
    deck_id = extract_archidekt_deck_id(url_or_id)
    api_url = ARCHIDEKT_API_URL.format(deck_id=deck_id)
    canonical_url = (
        url_or_id.strip()
        if is_archidekt_url(url_or_id)
        else f"https://archidekt.com/decks/{deck_id}"
    )

    headers = {
        "User-Agent": DEFAULT_USER_AGENT,
        "Accept": "application/json",
    }

    owns_client = http_client is None
    client = http_client or httpx.Client(timeout=20.0, follow_redirects=True)
    try:
        response = client.get(api_url, headers=headers)
    except httpx.HTTPError as exc:
        raise DeckImportError(
            code="ARCHIDEKT_FETCH_FAILED",
            message=f"Network error while contacting Archidekt: {exc}",
            status_code=502,
            fallback_action="paste_plain_text",
            source="archidekt",
        ) from exc
    finally:
        if owns_client:
            client.close()

    if response.status_code == 404:
        raise DeckImportError(
            code="DECK_NOT_FOUND",
            message=f"Archidekt deck '{deck_id}' was not found or is private.",
            status_code=404,
            source="archidekt",
        )
    if response.status_code >= 400:
        raise DeckImportError(
            code="ARCHIDEKT_FETCH_FAILED",
            message=f"Archidekt returned HTTP {response.status_code} for deck '{deck_id}'.",
            status_code=502,
            fallback_action="paste_plain_text",
            source="archidekt",
        )

    try:
        payload = response.json()
    except ValueError as exc:
        raise DeckImportError(
            code="ARCHIDEKT_INVALID_RESPONSE",
            message="Archidekt returned non-JSON content.",
            status_code=502,
            fallback_action="paste_plain_text",
            source="archidekt",
        ) from exc

    return parse_archidekt_payload(payload, source_url=canonical_url)

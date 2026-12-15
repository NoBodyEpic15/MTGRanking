"""Moxfield deck URL importer with Cloudflare/403 fallback handling."""

from __future__ import annotations

import re
from typing import Any

import httpx

from app.card_intel.scryfall_parser import normalize_card_name
from app.config import get_settings
from app.importers.models import (
    DeckImportError,
    ImportIssue,
    MoxfieldBlockedError,
    ParsedDeck,
    RawDeckEntry,
    SectionName,
)

MOXFIELD_URL_RE = re.compile(
    r"https?://(?:www\.)?moxfield\.com/decks/(?P<deck_id>[A-Za-z0-9_-]+)(?:[/?#].*)?$",
    re.IGNORECASE,
)
MOXFIELD_API_URL = "https://api2.moxfield.com/v3/decks/all/{deck_id}"


def is_moxfield_url(value: str) -> bool:
    """Return True if the input looks like a Moxfield deck URL."""
    return MOXFIELD_URL_RE.match(value.strip()) is not None


def extract_moxfield_deck_id(url_or_id: str) -> str:
    """Extract public deck ID from a Moxfield deck URL."""
    cleaned = url_or_id.strip()
    match = MOXFIELD_URL_RE.match(cleaned)
    if match:
        return match.group("deck_id")
    if re.fullmatch(r"[A-Za-z0-9_-]{6,32}", cleaned):
        return cleaned
    raise DeckImportError(
        code="INVALID_MOXFIELD_URL",
        message=f"Could not parse a Moxfield deck ID from: '{url_or_id}'.",
        status_code=400,
        source="moxfield",
    )


def _iter_board_entries(board_data: Any) -> list[dict[str, Any]]:
    if not isinstance(board_data, dict):
        return []
    cards = board_data.get("cards", board_data)
    if isinstance(cards, dict):
        return [v for v in cards.values() if isinstance(v, dict)]
    if isinstance(cards, list):
        return [v for v in cards if isinstance(v, dict)]
    return []


def _extract_board_cards(board_data: Any, section: SectionName) -> list[RawDeckEntry]:
    entries: list[RawDeckEntry] = []
    for item in _iter_board_entries(board_data):
        card_obj = item.get("card") if isinstance(item.get("card"), dict) else item
        if not isinstance(card_obj, dict):
            continue
        card_name = str(card_obj.get("name") or "").strip()
        if not card_name:
            continue
        raw_qty = item.get("quantity")
        quantity = int(raw_qty) if raw_qty is not None else 1
        if quantity <= 0:
            continue
        oracle_id_hint = card_obj.get("oracle_id") or card_obj.get("oracleId")
        if not isinstance(oracle_id_hint, str) or not oracle_id_hint.strip():
            oracle_id_hint = None

        entries.append(
            RawDeckEntry(
                name=card_name,
                quantity=quantity,
                section=section,
                oracle_id_hint=oracle_id_hint,
            )
        )
    return entries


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


def parse_moxfield_payload(
    payload: dict[str, Any],
    *,
    source_url: str | None = None,
) -> ParsedDeck:
    """Convert raw Moxfield v3 (or legacy v2) deck JSON payload into a ParsedDeck."""
    boards = payload.get("boards") if isinstance(payload.get("boards"), dict) else {}

    commanders = _extract_board_cards(
        boards.get("commanders") if boards else payload.get("commanders"),
        section="commander",
    )
    mainboard = _extract_board_cards(
        boards.get("mainboard") if boards else payload.get("mainboard"),
        section="mainboard",
    )
    sideboard = _extract_board_cards(
        boards.get("sideboard") if boards else payload.get("sideboard"),
        section="sideboard",
    )
    companions = _extract_board_cards(
        boards.get("companions") if boards else payload.get("companions"),
        section="sideboard",
    )
    maybeboard = _extract_board_cards(
        boards.get("maybeboard") if boards else payload.get("maybeboard"),
        section="maybeboard",
    )
    ignored_cards = [*sideboard, *companions, *maybeboard]

    warnings: list[ImportIssue] = []
    if ignored_cards:
        ignored_count = sum(c.quantity for c in ignored_cards)
        warnings.append(
            ImportIssue(
                code="IGNORED_NON_DECK_CARDS",
                severity="warning",
                message=(
                    f"Excluded {ignored_count} card(s) from Moxfield sideboard/maybeboard."
                ),
            )
        )

    deck_name = str(payload.get("name") or "").strip() or None
    return ParsedDeck(
        source_type="moxfield",
        source_url=source_url,
        deck_name=deck_name,
        commanders=_consolidate_entries(commanders),
        mainboard=_consolidate_entries(mainboard),
        ignored_cards=_consolidate_entries(ignored_cards),
        parse_warnings=warnings,
    )


def fetch_moxfield_deck(
    url_or_id: str,
    *,
    user_agent: str | None = None,
    http_client: httpx.Client | None = None,
) -> ParsedDeck:
    """Fetch a public Moxfield deck via API with MOXFIELD_USER_AGENT and Cloudflare fallback."""
    deck_id = extract_moxfield_deck_id(url_or_id)
    api_url = MOXFIELD_API_URL.format(deck_id=deck_id)
    canonical_url = (
        url_or_id.strip()
        if is_moxfield_url(url_or_id)
        else f"https://www.moxfield.com/decks/{deck_id}"
    )

    resolved_ua = (user_agent or get_settings().moxfield_user_agent).strip()
    headers = {
        "User-Agent": resolved_ua,
        "Accept": "application/json",
    }

    owns_client = http_client is None
    client = http_client or httpx.Client(timeout=20.0, follow_redirects=True)
    try:
        response = client.get(api_url, headers=headers)
    except httpx.HTTPError as exc:
        raise DeckImportError(
            code="MOXFIELD_FETCH_FAILED",
            message=(
                f"Network error while contacting Moxfield: {exc}. "
                "You can export the decklist as plain text and paste it directly."
            ),
            status_code=502,
            fallback_action="paste_plain_text",
            source="moxfield",
        ) from exc
    finally:
        if owns_client:
            client.close()

    content_type = response.headers.get("content-type", "").lower()
    if response.status_code in {403, 429, 503} or "text/html" in content_type:
        raise MoxfieldBlockedError()

    if response.status_code == 404:
        raise DeckImportError(
            code="DECK_NOT_FOUND",
            message=f"Moxfield deck '{deck_id}' was not found or is private.",
            status_code=404,
            source="moxfield",
        )

    if response.status_code >= 400:
        raise DeckImportError(
            code="MOXFIELD_FETCH_FAILED",
            message=(
                f"Moxfield returned HTTP {response.status_code} for deck '{deck_id}'. "
                "Try pasting the plain-text export instead."
            ),
            status_code=502,
            fallback_action="paste_plain_text",
            source="moxfield",
        )

    try:
        payload = response.json()
    except ValueError as exc:
        raise MoxfieldBlockedError(
            "Moxfield returned an unexpected non-JSON response (likely Cloudflare protection). "
            "Please export the deck as plain text and paste it directly."
        ) from exc

    return parse_moxfield_payload(payload, source_url=canonical_url)

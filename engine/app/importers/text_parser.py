"""Plain-text decklist parser supporting Moxfield, Archidekt, and MTGO formats."""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Literal

from app.card_intel.scryfall_parser import normalize_card_name
from app.importers.models import (
    DeckImportError,
    ImportIssue,
    ParsedDeck,
    RawDeckEntry,
    ResolvedDeckCard,
    SectionName,
)
from app.importers.resolver import CardResolver

_COMMANDER_HEADERS = {"commander", "commanders", "cmdr", "edh"}
_MAINBOARD_HEADERS = {
    "deck",
    "main",
    "mainboard",
    "maindeck",
    "main deck",
    "creatures",
    "creature",
    "artifacts",
    "artifact",
    "instants",
    "instant",
    "sorceries",
    "sorcery",
    "enchantments",
    "enchantment",
    "planeswalkers",
    "planeswalker",
    "lands",
    "land",
    "battles",
    "battle",
    "spells",
}
_SIDEBOARD_HEADERS = {"sideboard", "side board", "sb", "companion", "companions"}
_MAYBEBOARD_HEADERS = {"maybeboard", "maybe", "considering", "tokens", "wishlist"}

_QTY_PREFIX_RE = re.compile(r"^(?P<qty>\d+)\s*[xX]?\s+(?P<rest>.+)$")
_HEADER_COUNT_RE = re.compile(r"\s*\(\d+\)\s*$")
_SINGLE_SLASH_RE = re.compile(r"\s+/\s+")

# Trailing metadata suffixes stripped iteratively from the right side of a card line.
_TRAILING_ARCHIDEKT_COLOR_RE = re.compile(r"\s*\^[^^]+\^\s*$")
_TRAILING_BRACKET_TAG_RE = re.compile(r"\s*\[(?P<tag>[^\]]+)\]\s*$")
_TRAILING_CURLY_MARKER_RE = re.compile(r"\s*\{(?P<tag>[^}]+)\}\s*$")
_TRAILING_STAR_MARKER_RE = re.compile(r"\s*\*(?P<marker>[A-Za-z]+)\*\s*$")
_TRAILING_FOIL_PAREN_RE = re.compile(r"\s*\([Ff]\)\s*$")
_TRAILING_HASH_TAG_RE = re.compile(r"\s+#[A-Za-z0-9_-]+\s*$")
_TRAILING_SET_COLLECTOR_RE = re.compile(
    r"\s*(?:\([A-Za-z0-9]{2,6}\)|\[[A-Za-z0-9]{2,6}\])(?:\s+[A-Za-z0-9★☆†*_-]+)?\s*$"
)


def _detect_section_header(raw_line: str) -> SectionName | None:
    """Return a canonical SectionName if `raw_line` is a recognized section header."""
    candidate = raw_line.strip()
    if not candidate:
        return None
    if candidate.startswith("//"):
        candidate = candidate[2:].strip()
    elif candidate.startswith("#"):
        candidate = candidate[1:].strip()

    candidate = _HEADER_COUNT_RE.sub("", candidate).rstrip(":").strip().lower()
    if candidate in _COMMANDER_HEADERS:
        return "commander"
    if candidate in _MAINBOARD_HEADERS:
        return "mainboard"
    if candidate in _SIDEBOARD_HEADERS:
        return "sideboard"
    if candidate in _MAYBEBOARD_HEADERS:
        return "maybeboard"
    return None


def _strip_trailing_metadata(
    rest: str, current_section: SectionName
) -> tuple[str, SectionName]:
    """Strip Moxfield/Archidekt/MTGO suffixes while detecting inline section overrides."""
    text = rest.strip()
    target_section = current_section

    while text:
        match = _TRAILING_ARCHIDEKT_COLOR_RE.search(text)
        if match:
            text = text[: match.start()].rstrip()
            continue

        match = _TRAILING_STAR_MARKER_RE.search(text)
        if match:
            marker = match.group("marker").upper()
            if marker in {"CMDR", "COMMANDER"}:
                target_section = "commander"
            text = text[: match.start()].rstrip()
            continue

        match = _TRAILING_FOIL_PAREN_RE.search(text)
        if match:
            text = text[: match.start()].rstrip()
            continue

        match = _TRAILING_CURLY_MARKER_RE.search(text)
        if match:
            curly = match.group("tag").lower()
            if "nodeck" in curly:
                target_section = "maybeboard"
            text = text[: match.start()].rstrip()
            continue

        match = _TRAILING_BRACKET_TAG_RE.search(text)
        if match:
            tag_content = match.group("tag").strip()
            tag_lower = tag_content.lower()
            # Keep set codes like [CMM] separate from Archidekt category tags like [Commander{top}]
            if "commander" in tag_lower:
                target_section = "commander"
            elif "maybeboard" in tag_lower or "nodeck" in tag_lower:
                target_section = "maybeboard"
            elif "sideboard" in tag_lower:
                target_section = "sideboard"
            text = text[: match.start()].rstrip()
            continue

        match = _TRAILING_HASH_TAG_RE.search(text)
        if match:
            text = text[: match.start()].rstrip()
            continue

        match = _TRAILING_SET_COLLECTOR_RE.search(text)
        if match:
            text = text[: match.start()].rstrip()
            continue

        break

    if " // " not in text:
        text = _SINGLE_SLASH_RE.sub(" // ", text)
    text = " ".join(text.split())
    return text, target_section


def _consolidate_raw_entries(entries: Sequence[RawDeckEntry]) -> list[RawDeckEntry]:
    merged: dict[tuple[str, str], RawDeckEntry] = {}
    for entry in entries:
        key = (entry.section, normalize_card_name(entry.name))
        existing = merged.get(key)
        if existing is None:
            merged[key] = entry.model_copy()
        else:
            existing.quantity += entry.quantity
    return list(merged.values())


def parse_decklist_text(text: str, deck_name: str | None = None) -> ParsedDeck:
    """Parse a plain-text Commander decklist (Moxfield, Archidekt, or MTGO format)."""
    if not text or not text.strip():
        raise DeckImportError(
            code="EMPTY_DECKLIST",
            message="Decklist input cannot be empty.",
            status_code=400,
            source="text",
        )

    current_section: SectionName = "mainboard"
    commanders: list[RawDeckEntry] = []
    mainboard: list[RawDeckEntry] = []
    ignored_cards: list[RawDeckEntry] = []
    warnings: list[ImportIssue] = []

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        header_section = _detect_section_header(line)
        if header_section is not None:
            current_section = header_section
            continue

        # Ignore comment lines (do not touch mid-line '//' in split/DFC names).
        if line.startswith("//") or line.startswith("#"):
            continue

        qty_match = _QTY_PREFIX_RE.match(line)
        if qty_match:
            quantity = int(qty_match.group("qty"))
            if quantity <= 0:
                warnings.append(
                    ImportIssue(
                        code="INVALID_QUANTITY",
                        severity="warning",
                        message=f"Ignored line with non-positive quantity: '{line}'.",
                    )
                )
                continue
            rest = qty_match.group("rest")
        else:
            quantity = 1
            rest = line

        card_name, entry_section = _strip_trailing_metadata(rest, current_section)
        if not card_name:
            warnings.append(
                ImportIssue(
                    code="UNPARSEABLE_LINE",
                    severity="warning",
                    message=f"Could not extract a card name from line: '{line}'.",
                )
            )
            continue

        entry = RawDeckEntry(
            name=card_name,
            quantity=quantity,
            section=entry_section,
            raw_line=raw_line,
        )
        if entry_section == "commander":
            commanders.append(entry)
        elif entry_section in {"sideboard", "maybeboard"}:
            ignored_cards.append(entry)
        else:
            mainboard.append(entry)

    if ignored_cards:
        ignored_count = sum(c.quantity for c in ignored_cards)
        warnings.append(
            ImportIssue(
                code="IGNORED_NON_DECK_CARDS",
                severity="warning",
                message=(
                    f"Excluded {ignored_count} card(s) from sideboard/maybeboard "
                    "before Commander evaluation."
                ),
            )
        )

    return ParsedDeck(
        source_type="text",
        deck_name=deck_name,
        commanders=_consolidate_raw_entries(commanders),
        mainboard=_consolidate_raw_entries(mainboard),
        ignored_cards=_consolidate_raw_entries(ignored_cards),
        parse_warnings=warnings,
    )


def parse_and_resolve_text(
    text: str,
    resolver: CardResolver,
    *,
    commander_overrides: Sequence[str] | None = None,
    deck_name: str | None = None,
) -> tuple[
    ParsedDeck,
    list[ResolvedDeckCard],
    list[ResolvedDeckCard],
    list[str],
    list[ImportIssue],
]:
    """Parse decklist text and immediately resolve entries against a CardResolver."""
    parsed = parse_decklist_text(text, deck_name=deck_name)
    commanders, mainboard, unresolved, warnings = resolver.resolve_deck(
        parsed, commander_overrides=commander_overrides
    )
    return parsed, commanders, mainboard, unresolved, warnings


SectionLiteral = Literal["commander", "mainboard", "sideboard", "maybeboard"]

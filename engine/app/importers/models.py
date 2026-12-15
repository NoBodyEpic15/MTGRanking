"""Pydantic schemas and structured exceptions for deck importing and resolution."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

SectionName = Literal["commander", "mainboard", "sideboard", "maybeboard"]
SourceType = Literal["text", "archidekt", "moxfield"]
ImportSourceInput = Literal["auto", "text", "archidekt", "moxfield"]
MatchMethod = Literal["oracle_id", "exact_name", "front_face", "trigram", "unresolved"]


class ImportIssue(BaseModel):
    """Structured warning or validation error surfaced during import/legality checks."""

    code: str
    severity: Literal["error", "warning"]
    message: str
    card_name: str | None = None


class ImportErrorDetail(BaseModel):
    """Structured HTTP error payload returned when deck importing fails."""

    code: str
    message: str
    fallback_action: str | None = None
    source: str | None = None


class DeckImportError(Exception):
    """Domain error raised by URL or text importers with structured API metadata."""

    def __init__(
        self,
        *,
        code: str,
        message: str,
        status_code: int = 400,
        fallback_action: str | None = None,
        source: str | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.fallback_action = fallback_action
        self.source = source

    def to_detail(self) -> ImportErrorDetail:
        return ImportErrorDetail(
            code=self.code,
            message=self.message,
            fallback_action=self.fallback_action,
            source=self.source,
        )


class MoxfieldBlockedError(DeckImportError):
    """Raised when Cloudflare or Moxfield blocks direct API fetching."""

    def __init__(
        self,
        message: str = (
            "Moxfield blocked the automated request (Cloudflare/403). "
            "Please export the deck as plain text from Moxfield and paste it directly."
        ),
    ) -> None:
        super().__init__(
            code="MOXFIELD_CLOUDFLARE_BLOCKED",
            message=message,
            status_code=502,
            fallback_action="paste_plain_text",
            source="moxfield",
        )


class RawDeckEntry(BaseModel):
    """Single card line extracted from plain text, Archidekt, or Moxfield."""

    name: str
    quantity: int = Field(default=1, ge=1)
    section: SectionName = "mainboard"
    oracle_id_hint: str | None = None
    raw_line: str | None = None


class ParsedDeck(BaseModel):
    """Intermediate deck representation before card catalog resolution."""

    source_type: SourceType
    source_url: str | None = None
    deck_name: str | None = None
    commanders: list[RawDeckEntry] = Field(default_factory=list)
    mainboard: list[RawDeckEntry] = Field(default_factory=list)
    ignored_cards: list[RawDeckEntry] = Field(default_factory=list)
    parse_warnings: list[ImportIssue] = Field(default_factory=list)


class CardRecord(BaseModel):
    """Canonical card catalog row matching the PostgreSQL `cards` table."""

    oracle_id: str
    name: str
    name_normalized: str
    front_face_name: str | None = None
    layout: str = "normal"
    mana_cost: str | None = None
    cmc: float = 0.0
    type_line: str = ""
    oracle_text: str = ""
    colors: list[str] = Field(default_factory=list)
    color_identity: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    legalities: dict[str, str] = Field(default_factory=dict)
    edhrec_rank: int | None = None
    prices: dict[str, Any] = Field(default_factory=dict)
    image_uris: dict[str, Any] = Field(default_factory=dict)
    card_faces: list[dict[str, Any]] = Field(default_factory=list)
    oracle_tags: list[str] = Field(default_factory=list)


class ResolvedDeckCard(BaseModel):
    """Deck entry enriched with Scryfall catalog metadata (or flagged unresolved)."""

    input_name: str
    quantity: int = Field(default=1, ge=1)
    section: Literal["commander", "mainboard"]
    resolved: bool
    match_method: MatchMethod
    similarity: float | None = None

    oracle_id: str | None = None
    name: str | None = None
    front_face_name: str | None = None
    layout: str = "normal"
    mana_cost: str | None = None
    cmc: float = 0.0
    type_line: str = ""
    oracle_text: str = ""
    colors: list[str] = Field(default_factory=list)
    color_identity: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    legalities: dict[str, str] = Field(default_factory=dict)
    edhrec_rank: int | None = None
    prices: dict[str, Any] = Field(default_factory=dict)
    image_uris: dict[str, Any] = Field(default_factory=dict)
    card_faces: list[dict[str, Any]] = Field(default_factory=list)
    oracle_tags: list[str] = Field(default_factory=list)


class LegalityReport(BaseModel):
    """Structured Commander format legality assessment."""

    is_legal: bool
    total_cards: int
    commander_count: int
    mainboard_count: int
    color_identity: list[str] = Field(default_factory=list)
    errors: list[ImportIssue] = Field(default_factory=list)
    warnings: list[ImportIssue] = Field(default_factory=list)


class DeckImportRequest(BaseModel):
    """API request payload for `POST /api/v1/import`."""

    input: str = Field(
        ...,
        min_length=1,
        description="Decklist text, Archidekt URL, or Moxfield URL",
    )
    source: ImportSourceInput = "auto"
    commander_overrides: list[str] | None = None
    deck_name: str | None = None


class DeckImportResponse(BaseModel):
    """API response payload for `POST /api/v1/import`."""

    source_type: SourceType
    source_url: str | None = None
    deck_name: str | None = None
    deck_hash: str
    commanders: list[ResolvedDeckCard] = Field(default_factory=list)
    mainboard: list[ResolvedDeckCard] = Field(default_factory=list)
    ignored_cards: list[RawDeckEntry] = Field(default_factory=list)
    unresolved_cards: list[str] = Field(default_factory=list)
    legality: LegalityReport
    warnings: list[ImportIssue] = Field(default_factory=list)

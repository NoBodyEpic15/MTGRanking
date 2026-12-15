"""Deck importers (plain text, Archidekt, Moxfield), card resolver, and legality validator."""

from app.importers.archidekt import (
    extract_archidekt_deck_id,
    fetch_archidekt_deck,
    is_archidekt_url,
    parse_archidekt_payload,
)
from app.importers.models import (
    CardRecord,
    DeckImportError,
    DeckImportRequest,
    DeckImportResponse,
    ImportErrorDetail,
    ImportIssue,
    LegalityReport,
    MoxfieldBlockedError,
    ParsedDeck,
    RawDeckEntry,
    ResolvedDeckCard,
)
from app.importers.moxfield import (
    extract_moxfield_deck_id,
    fetch_moxfield_deck,
    is_moxfield_url,
    parse_moxfield_payload,
)
from app.importers.resolver import (
    CardCatalog,
    CardResolver,
    InMemoryCardCatalog,
    PostgresCardCatalog,
    trigram_similarity,
)
from app.importers.text_parser import parse_and_resolve_text, parse_decklist_text
from app.importers.validator import (
    is_legal_solo_commander,
    is_valid_commander_pair,
    validate_commander_deck,
)

__all__ = [
    "CardCatalog",
    "CardRecord",
    "CardResolver",
    "DeckImportError",
    "DeckImportRequest",
    "DeckImportResponse",
    "ImportErrorDetail",
    "ImportIssue",
    "InMemoryCardCatalog",
    "LegalityReport",
    "MoxfieldBlockedError",
    "ParsedDeck",
    "PostgresCardCatalog",
    "RawDeckEntry",
    "ResolvedDeckCard",
    "extract_archidekt_deck_id",
    "extract_moxfield_deck_id",
    "fetch_archidekt_deck",
    "fetch_moxfield_deck",
    "is_archidekt_url",
    "is_legal_solo_commander",
    "is_moxfield_url",
    "is_valid_commander_pair",
    "parse_and_resolve_text",
    "parse_archidekt_payload",
    "parse_decklist_text",
    "parse_moxfield_payload",
    "trigram_similarity",
    "validate_commander_deck",
]

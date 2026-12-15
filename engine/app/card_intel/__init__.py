"""Card intelligence modules: Scryfall normalization, oracle tags, and mechanics."""

from app.card_intel.mechanic_extractor import extract_card_mechanics
from app.card_intel.oracle_tags import (
    CANONICAL_TAG_ALIASES,
    KNOWN_FAST_MANA_NAMES,
    TagDefinition,
    TagHierarchy,
    apply_canonical_role_tags,
)
from app.card_intel.scryfall_parser import (
    extract_card_faces,
    extract_image_uris,
    normalize_card_name,
    normalize_scryfall_card,
)

__all__ = [
    "CANONICAL_TAG_ALIASES",
    "KNOWN_FAST_MANA_NAMES",
    "TagDefinition",
    "TagHierarchy",
    "apply_canonical_role_tags",
    "extract_card_faces",
    "extract_card_mechanics",
    "extract_image_uris",
    "normalize_card_name",
    "normalize_scryfall_card",
]

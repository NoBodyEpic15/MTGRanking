"""Mechanic extraction stub (expanded in Step 3 for Commander Lenses)."""

from __future__ import annotations

from typing import Any


def extract_card_mechanics(card: dict[str, Any]) -> dict[str, Any]:
    """Extract structured mechanic signals from normalized card metadata."""
    oracle_text = str(card.get("oracle_text") or "").lower()
    keywords = {str(k).lower() for k in (card.get("keywords") or [])}
    oracle_tags = set(card.get("oracle_tags") or [])

    return {
        "keywords": sorted(keywords),
        "oracle_tags": sorted(oracle_tags),
        "mentions_graveyard": "graveyard" in oracle_text,
        "mentions_library": "library" in oracle_text,
        "creates_tokens": "create" in oracle_text and "token" in oracle_text,
        "is_extra_turn": "extra turn" in oracle_text or "extra-turn" in oracle_tags,
    }

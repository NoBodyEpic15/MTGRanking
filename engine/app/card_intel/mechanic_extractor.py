"""Structured signals with compatibility flags for earlier consumers."""

from __future__ import annotations

from typing import Any

from app.card_intel.signals import profile


def extract_card_mechanics(card: dict[str, Any]) -> dict[str, Any]:
    """Extract structured mechanic signals from normalized card metadata."""
    oracle_text = str(card.get("oracle_text") or "").lower()
    keywords = {str(k).lower() for k in (card.get("keywords") or [])}
    oracle_tags = set(card.get("oracle_tags") or [])

    signals = profile(card).signals
    return {
        "keywords": sorted(keywords),
        "oracle_tags": sorted(oracle_tags),
        "mentions_graveyard": "graveyard" in oracle_text,
        "mentions_library": "library" in oracle_text,
        "signals": [s.model_dump() for s in signals],
        "creates_tokens": any(s.channel == "token" and s.direction == "provides" for s in signals),
        "is_extra_turn": "extra turn" in oracle_text or "extra-turn" in oracle_tags,
    }

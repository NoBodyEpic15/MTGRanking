"""Boundary for resolved deck entries and a DeckLensEvaluation."""

import re
from collections.abc import Sequence
from typing import TYPE_CHECKING

from .base import Card, Deck

if TYPE_CHECKING:
    from app.importers.models import ResolvedDeckCard
    from app.lenses.models import DeckLensEvaluation


def from_resolved(
    commanders: Sequence["ResolvedDeckCard"],
    mainboard: Sequence["ResolvedDeckCard"],
    evaluation: "DeckLensEvaluation",
) -> Deck:
    def expand(entries):
        for entry in entries:
            if not entry.resolved:
                raise ValueError(f"Unresolved card {entry.input_name}")
            name = entry.name or entry.input_name
            adj = evaluation.card_adjustments.get(name)
            line = entry.type_line.split(" // ")[0].lower()
            land = "land" in line.split()
            text = entry.oracle_text.split("//")[0].lower()
            tags = {tag.lower() for tag in entry.oracle_tags}
            # Only recurring sources and battlefield land searches count as ramp.
            source = bool(tags & {"mana-rock", "mana-dork", "land-ramp"}) or (
                "{t}: add" in text
                or ("search your library" in text and "land" in text and "battlefield" in text)
            )
            ramp = 0 if land or not source else (2 if name == "Sol Ring" else 1)
            role = adj.role_classification if adj else "neutral"
            card = Card(
                name,
                entry.cmc,
                adj.effective_cmc if adj else None,
                land,
                bool(re.search(r"enters (?:the battlefield )?tapped", text)),
                ramp,
                role == "enabler",
                role == "payoff",
            )
            yield from [card] * entry.quantity

    return Deck(tuple(expand(commanders)), tuple(expand(mainboard)))

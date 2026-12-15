"""Boundary for resolved deck entries and a DeckLensEvaluation."""

import re
from collections.abc import Sequence
from typing import TYPE_CHECKING

from .base import Card, Deck

if TYPE_CHECKING:
    from app.importers.models import ResolvedDeckCard
    from app.lenses.models import DeckLensEvaluation


def features(entry, text, line, name):
    symbols = re.findall(r"\{([^}]+)\}", (entry.mana_cost or "").split("//")[0])
    pips = tuple(s.replace("/", "") for s in symbols if re.fullmatch("[WUBRGC](/[WUBRG])*", s))
    supported = all(s.isdigit() or re.fullmatch("[WUBRGC](/[WUBRG])*", s) for s in symbols)
    colors = set()
    for word, code in zip(
        ("plains", "island", "swamp", "mountain", "forest"), "WUBRG", strict=True
    ):
        if word in line.split():
            colors.add(code)
    for production in re.findall(r"add ([^.]+)", text):
        colors.update(re.findall(r"\{([wubrgc])\}", production))
    if "any color" in text or "any one color" in text:
        colors.update("WUBRG")
    if "search your library" in text and "battlefield" in text:
        if "basic land" in text:
            colors.update("WUBRG")
        else:
            for word, code in zip(
                ("plains", "island", "swamp", "mountain", "forest"), "WUBRG", strict=True
            ):
                if word in text:
                    colors.add(code)
    immediate = "instant" in line or "sorcery" in line
    draw = 0
    if immediate:
        for i, n in enumerate(("a", "two", "three", "four"), 1):
            if text.startswith(f"draw {n} card"):
                draw = i
    tutor = {
        "Demonic Tutor": "hand",
        "Diabolic Tutor": "hand",
        "Vampiric Tutor": "top",
        "Imperial Seal": "top",
    }.get(name, "")
    return dict(
        pips=pips,
        source="".join(sorted({x.upper() for x in colors})),
        mana_supported=supported,
        draw=draw,
        tutor=tutor,
        creature="creature" in line,
        removal=immediate
        and (
            "destroy target creature" in text
            or "exile target creature" in text
            or "destroy target nonland permanent" in text
        ),
        wipe=immediate and ("destroy all creatures" in text or "exile all creatures" in text),
        protection=immediate and "hexproof" in text and "you control" in text,
    )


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
                **features(entry, text, line, name),
            )
            yield from [card] * entry.quantity

    return Deck(tuple(expand(commanders)), tuple(expand(mainboard)))

"""Hypergeometric color-fixing math and mana-base diagnostics."""

from __future__ import annotations

import re
from collections.abc import Sequence
from math import comb

from app.analyzer.models import ColorFixingMetric
from app.importers.models import ResolvedDeckCard

WUBRG_ORDER: tuple[str, ...] = ("W", "U", "B", "R", "G")
_TYPE_WORD_RE = re.compile(r"[a-z]+")
_SIMPLE_PIP_RE = re.compile(r"\{([WUBRG])\}", re.IGNORECASE)
_HYBRID_OR_PHYREXIAN_RE = re.compile(r"\{([WUBRG2P])/([WUBRGP])\}", re.IGNORECASE)
_ADD_CLAUSE_RE = re.compile(r"add\s+([^\n.]+)", re.IGNORECASE)
_MANA_SYMBOL_RE = re.compile(r"\{([WUBRG])\}", re.IGNORECASE)

_BASIC_SUBTYPE_COLOR: dict[str, str] = {
    "plains": "W",
    "island": "U",
    "swamp": "B",
    "mountain": "R",
    "forest": "G",
}


def hypergeometric_at_least(
    population: int,
    successes: int,
    draws: int,
    min_hits: int = 1,
) -> float:
    """Compute exact P(X >= min_hits) for X ~ Hypergeometric(population, successes, draws)."""
    if min_hits <= 0:
        return 1.0
    if population <= 0 or draws <= 0 or successes < min_hits:
        return 0.0
    if draws >= population:
        return 1.0 if successes >= min_hits else 0.0

    total_ways = comb(population, draws)
    if total_ways == 0:
        return 0.0

    fail_ways = 0
    max_miss_k = min(min_hits - 1, successes, draws)
    for k in range(max_miss_k + 1):
        remaining_pop = population - successes
        remaining_draws = draws - k
        if 0 <= remaining_draws <= remaining_pop:
            fail_ways += comb(successes, k) * comb(remaining_pop, remaining_draws)

    prob = 1.0 - (fail_ways / total_ways)
    return round(max(0.0, min(1.0, prob)), 4)


def parse_mana_pips(mana_cost: str | None) -> dict[str, int]:
    """Count colored mana pips per WUBRG color in a card's mana cost."""
    counts = {c: 0 for c in WUBRG_ORDER}
    if not mana_cost:
        return counts

    front_cost = mana_cost.split("//", 1)[0]
    for match in _SIMPLE_PIP_RE.finditer(front_cost):
        counts[match.group(1).upper()] += 1
    for match in _HYBRID_OR_PHYREXIAN_RE.finditer(front_cost):
        left, right = match.group(1).upper(), match.group(2).upper()
        if left in counts:
            counts[left] += 1
        if right in counts and right != left:
            counts[right] += 1
    return counts


def _front_type_line(card: ResolvedDeckCard) -> str:
    if card.card_faces and isinstance(card.card_faces[0], dict):
        ft = str(card.card_faces[0].get("type_line") or "").strip()
        if ft:
            return ft
    return card.type_line.split("//", 1)[0].strip()


def is_land_card(card: ResolvedDeckCard) -> bool:
    """Return True if the card's front face is a Land."""
    front = _front_type_line(card).lower().split("—", 1)[0]
    return "land" in _TYPE_WORD_RE.findall(front)


def is_untapped_land(card: ResolvedDeckCard) -> bool:
    """Estimate whether a land can enter the battlefield untapped."""
    if not is_land_card(card):
        return False
    text = card.oracle_text.lower()
    tapped_phrases = ("enters tapped", "enters the battlefield tapped")
    if any(p in text for p in tapped_phrases):
        if "unless" in text or "you may pay" in text:
            return True
        return False
    return True


def detect_produced_colors(
    card: ResolvedDeckCard,
    deck_color_identity: Sequence[str],
) -> set[str]:
    """Infer which colors in `deck_color_identity` a land or mana source can produce."""
    deck_colors = {c.upper() for c in deck_color_identity if c.upper() in WUBRG_ORDER}
    if not deck_colors:
        return set()

    produced: set[str] = set()
    type_lower = card.type_line.lower()
    text_lower = card.oracle_text.lower()

    for subtype, color in _BASIC_SUBTYPE_COLOR.items():
        if subtype in type_lower and color in deck_colors:
            produced.add(color)

    if any(
        phrase in text_lower
        for phrase in (
            "mana of any color",
            "mana of any type",
            "one mana of any color",
            "search your library for a basic land",
        )
    ):
        produced.update(deck_colors)

    if "search your library for" in text_lower and "land" in text_lower:
        for subtype, color in _BASIC_SUBTYPE_COLOR.items():
            if subtype in text_lower and color in deck_colors:
                produced.add(color)

    for clause_match in _ADD_CLAUSE_RE.finditer(text_lower):
        clause = clause_match.group(1)
        for sym in _MANA_SYMBOL_RE.findall(clause):
            c = sym.upper()
            if c in deck_colors:
                produced.add(c)

    if is_land_card(card) and not produced and card.color_identity:
        for c in card.color_identity:
            cu = c.upper()
            if cu in deck_colors:
                produced.add(cu)

    return produced


def evaluate_color_fixing(
    commanders: Sequence[ResolvedDeckCard],
    mainboard: Sequence[ResolvedDeckCard],
) -> tuple[list[ColorFixingMetric], float, int]:
    """Evaluate per-color mana sources, hypergeometric probabilities, and untapped land ratio."""
    cmd_colors_set: set[str] = set()
    for cmd in commanders:
        for c in cmd.color_identity:
            if c.upper() in WUBRG_ORDER:
                cmd_colors_set.add(c.upper())

    if not cmd_colors_set:
        for card in mainboard:
            for c in card.color_identity:
                if c.upper() in WUBRG_ORDER:
                    cmd_colors_set.add(c.upper())

    deck_colors = [c for c in WUBRG_ORDER if c in cmd_colors_set]

    pip_totals = {c: 0 for c in deck_colors}
    land_sources = {c: 0 for c in deck_colors}
    cheap_ramp_sources = {c: 0 for c in deck_colors}

    total_lands = 0
    untapped_lands = 0
    deck_size = max(1, sum(c.quantity for c in mainboard))

    for card in mainboard:
        qty = card.quantity
        if is_land_card(card):
            total_lands += qty
            if is_untapped_land(card):
                untapped_lands += qty
            for c in detect_produced_colors(card, deck_colors):
                land_sources[c] += qty
        else:
            pips = parse_mana_pips(card.mana_cost)
            for c in deck_colors:
                pip_totals[c] += pips.get(c, 0) * qty

            tags = {t.lower() for t in card.oracle_tags}
            is_cheap_mana = card.cmc <= 2.0 and (
                bool(tags & {"ramp", "mana-rock", "mana-dork", "fast-mana"})
                or "{t}: add" in card.oracle_text.lower()
                or (
                    "search your library for" in card.oracle_text.lower()
                    and "land" in card.oracle_text.lower()
                )
            )
            if is_cheap_mana:
                for c in detect_produced_colors(card, deck_colors):
                    cheap_ramp_sources[c] += qty

    untapped_ratio = round(untapped_lands / total_lands, 4) if total_lands else 0.0

    metrics: list[ColorFixingMetric] = []
    for color in deck_colors:
        pips = pip_totals[color]
        # Weight cheap mana rocks/dorks at 0.5 source alongside actual lands.
        sources = land_sources[color] + (cheap_ramp_sources[color] // 2)
        recommended = max(12, min(32, round(12 + pips * 0.35)))

        # Turn 3 on play: 7 opening + 2 draws = 9 (use 10 to average play/draw + free mulligan)
        prob_t3 = hypergeometric_at_least(deck_size, sources, draws=10, min_hits=1)
        prob_t4 = hypergeometric_at_least(deck_size, sources, draws=11, min_hits=2)

        if pips == 0:
            status = "healthy"
        elif prob_t3 < 0.72 or (pips >= 25 and prob_t4 < 0.55):
            status = "shortage"
        elif prob_t3 < 0.85 or (pips >= 25 and prob_t4 < 0.70):
            status = "tight"
        else:
            status = "healthy"

        metrics.append(
            ColorFixingMetric(
                color=color,
                pip_count=pips,
                sources=sources,
                recommended_sources=recommended,
                prob_1_by_turn_3=prob_t3,
                prob_2_by_turn_4=prob_t4,
                status=status,
            )
        )

    return metrics, untapped_ratio, total_lands

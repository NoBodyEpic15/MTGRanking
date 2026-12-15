"""Conservative outcome labels for exact Spellbook lines. No bracket policy here."""

from dataclasses import dataclass

from app.card_intel.scryfall_parser import normalize_card_name
from app.combos.spellbook import ComboEntry, ComboLookupResponse


@dataclass(frozen=True)
class Line:
    pieces: frozenset[str]
    result: str
    points: float


def outcome(entry: ComboEntry) -> str:
    labels = {s.casefold().strip().rstrip(".") for s in entry.produces}
    if labels & {
        "win the game",
        "you win the game",
        "each opponent loses the game",
        "all opponents lose the game",
        "opponents lose the game",
    }:
        return "win"
    if labels & {
        "infinite damage",
        "infinite damage to each opponent",
        "infinite life loss for opponents",
        "infinite loss of life for opponents",
    }:
        return "damage"
    if any(s.startswith("infinite ") and "mana" in s for s in labels):
        return "mana"
    if labels & {"infinite card draw", "card advantage", "draw your library", "infinite draw"}:
        return "cards"
    if any(s.startswith("infinite ") for s in labels):
        return "engine"
    return "unknown"


def evaluate_lines(data: ComboLookupResponse | None) -> list[Line]:
    if data is None:
        return []
    exact = [*data.two_card_combos, *data.three_card_combos, *data.four_plus_card_combos]
    candidates = []
    for entry in exact:
        if entry.missing_cards or entry.template_requirements or not entry.pieces:
            continue
        if any(
            not p.is_in_deck
            or (p.must_be_commander and not p.is_commander)
            or not p.name.strip()
            or p.quantity < 1
            for p in entry.pieces
        ):
            continue
        names = frozenset(normalize_card_name(p.name) for p in entry.pieces)
        size = sum(p.quantity for p in entry.pieces)
        if entry.piece_count != len(entry.pieces) or size < 2:
            continue
        result = outcome(entry)
        # Heuristic starting points. Resource loops still require an outlet.
        base = {
            "win": 4.0,
            "damage": 3.4,
            "mana": 1.4,
            "cards": 1.0,
            "engine": 0.65,
            "unknown": 0.0,
        }[result]
        value = base * 2 / size
        candidates.append(Line(names, result, value))
    # Keep the strongest outcome per core, then discount overlapping alternatives.
    lines = []
    used = set()
    for line in sorted(candidates, key=lambda x: (-x.points, sorted(x.pieces), x.result)):
        if any(other.pieces <= line.pieces for other in lines):
            continue
        discount = 0.25 if line.pieces & used else (0.5 if used else 1)
        lines.append(Line(line.pieces, line.result, line.points * discount))
        if line.points:
            used.update(line.pieces)
    return lines

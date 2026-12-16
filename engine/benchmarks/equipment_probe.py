"""Small independent reference for equip -> toughness -> death -> draw scenarios."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Equipment:
    cost: int
    power: int
    toughness: int
    draw_on_death: int


def parse_equipment(text: str) -> Equipment | None:
    match = re.fullmatch(
        r"Equipped creature gets ([+-]\d+)/([+-]\d+)\.\n"
        r"Whenever equipped creature dies, draw (a card|two cards|three cards)\.\n"
        r"Equip \{(\d+)\}",
        text.strip(),
    )
    if not match:
        return None
    cards = {"a card": 1, "two cards": 2, "three cards": 3}
    return Equipment(int(match[4]), int(match[1]), int(match[2]), cards[match[3]])


def equip(
    item: Equipment,
    *,
    toughness: int,
    mana: int,
    buff=0,
    exile_instead=False,
    sacrifice_after=False,
):
    """One already deployed Equipment, legal target, empty stack, no marked damage."""
    if toughness + buff <= 0 or mana < 0:
        raise ValueError("Expected a live creature and nonnegative mana")
    if item.cost > mana:
        return dict(events=["unaffordable"], mana_left=mana, draws=0)
    events = ["equip"]
    if toughness + buff + item.toughness <= 0:
        events.append("zero_toughness")
    elif sacrifice_after:
        events.append("sacrifice")
    else:
        return dict(events=events, mana_left=mana - item.cost, draws=0)
    if exile_instead:
        events.append("exile")
        draws = 0
    else:
        events.extend(["dies", "draw"])
        draws = item.draw_on_death
    return dict(events=events, mana_left=mana - item.cost, draws=draws)


def scenarios(text):
    item = parse_equipment(text)
    if item is None:
        raise ValueError("Equipment text outside the reference grammar")
    return {
        "one_toughness": equip(item, toughness=1, mana=1),
        "two_toughness": equip(item, toughness=2, mana=1),
        "anthem": equip(item, toughness=1, mana=1, buff=1),
        "outlet_after_anthem": equip(item, toughness=1, mana=1, buff=1, sacrifice_after=True),
        "exile_replacement": equip(item, toughness=1, mana=1, exile_instead=True),
        "no_mana": equip(item, toughness=1, mana=0),
    }

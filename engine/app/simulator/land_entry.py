"""Printed conditions supported by the optional land-order study."""

import re
from dataclasses import dataclass

from .base import Card

BASIC = r"(plains|island|swamp|mountain|forest)"


@dataclass(frozen=True)
class LandEntry:
    types: frozenset[str]
    condition: str
    needs: tuple[str, ...] = ()
    untaps_gates: bool = False


def land_entry(line: str, text: str) -> LandEntry:
    types = frozenset(line.lower().split("//")[0].split())
    text = text.lower().split("//")[0]
    for condition, phrase in (
        ("opponents", "you have two or more opponents"),
        ("basics", "you control two or more basic lands"),
        ("slow", "you control two or more other lands"),
        ("fast", "you control two or fewer other lands"),
    ):
        if f"this land enters tapped unless {phrase}." in text:
            return LandEntry(types, condition)
    reveal = re.search(
        rf"as this land enters, you may reveal an? {BASIC} or {BASIC} card from your hand\. "
        r"if you don't, this land enters tapped\.",
        text,
    )
    if reveal:
        return LandEntry(types, "reveal", reveal.groups())
    check = re.search(
        rf"this land enters tapped unless you control an? {BASIC}(?: or an? {BASIC})?\.", text
    )
    if check:
        return LandEntry(types, "check", tuple(x for x in check.groups() if x))
    return LandEntry(types, "default", untaps_gates="gates you control enter untapped." in text)


def tapped(
    card: Card,
    entry: LandEntry | None,
    board: list[LandEntry],
    hand: list[LandEntry],
    opponents: int,
) -> bool:
    if entry is None:
        return card.tapped
    if "gate" in entry.types and any(p.untaps_gates for p in board):
        return False
    match entry.condition:
        case "opponents":
            return opponents < 2
        case "slow":
            return len(board) < 2
        case "fast":
            return len(board) > 2
        case "basics":
            return sum("basic" in p.types for p in board) < 2
        case "reveal" | "check":
            cards = hand if entry.condition == "reveal" else board
            return not any(p.types.intersection(entry.needs) for p in cards)
        case _:
            return card.tapped

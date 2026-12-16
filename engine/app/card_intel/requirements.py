"""Static eligibility filters and event patterns for front-face strategy evidence."""

import re
from collections.abc import Iterator
from typing import Literal

PARTY = {"cleric", "rogue", "warrior", "wizard"}
OUTLAWS = {"assassin", "mercenary", "pirate", "rogue", "warlock"}


def eligible(types: set[str], sub: set[str], mana_value: float, color_count: int) -> Iterator[str]:
    """Print characteristics can identify candidates, never a completed board state."""
    if "desert" in sub and "land" in types:
        yield "desert"
    if color_count >= 2:
        yield "multicolored"
    if types & {"legendary", "artifact"} or "saga" in sub:
        yield "historic"
    if "planeswalker" in types:
        yield "planeswalker"
    if "artifact" in types and "creature" not in types:
        yield "noncreature_artifact"
    if "enchantment" in types and "aura" not in sub:
        yield "non_aura_enchantment"
    if "creature" in types:
        if "legendary" in types:
            yield "legendary_creature"
        if sub & PARTY:
            yield "party_member"
            for role in sorted(sub & PARTY):
                yield "party_role:" + role
        if sub & OUTLAWS:
            yield "outlaw"
        if "enchantment" in types:
            yield "enchantment_creature"
    if "land" in types:
        return
    if "creature" in types and mana_value >= 4:
        yield "creature_mv4_plus"
    if mana_value >= 4 and (
        ("artifact" in types and "equipment" not in sub)
        or ("enchantment" in types and "aura" not in sub)
    ):
        yield "animate_mv4_plus"


ACTIONS = {
    "dice": r"\broll (?:a |an |\d+ |two |three |four |five |x )?(?:d\d+|six-sided dice)\b",
    "energy": r"\byou get (?:an amount of )?\{e\}",
    "convoke": r"^convoke\b",
    "surveil": r"\bsurveil (?:\d+|x)\b",
    "face_up": r"^(?:morph|megamorph|disguise) (?:\{|—)|\b(?:manifest|cloak) the top",
    "poison": r"^(?:toxic \d+|infect)\b|\beach opponent gets? (?:a|\d+) poison counters?",
}

REQUIREMENTS = {
    "dice": r"whenever you roll (?:one or more dice|a die)",
    "energy": r"\b(?:you (?:may )?pay|pay an amount of) \{e\}|^\{e\}(?:\{e\})*:",
    "convoke": r"you cast (?:another |a )?spell (?:that has|with) convoke",
    "surveil": r"whenever you surveil\b",
    "face_up": r"creature you control that was turned face up|you control is turned face up",
    "poison": r"\bcorrupted — |opponent (?:who )?has three or more poison counters",
    "desert": r"whenever a desert card is put into your graveyard|deserts? you control",
    "multicolored": r"target multicolored card from your graveyard|you cast a multicolored spell",
    "historic": r"cast a historic spell|play a historic land or cast a historic spell",
    "planeswalker": r"planeswalkers? you control|for each planeswalker you control",
    "legendary_creature": r"target legendary creature gains|legendary creatures you control",
    "party_member": r"\byour party\b|\byou have a full party\b",
    "outlaw": r"\boutlaws? you control\b",
    "noncreature_artifact": r"target noncreature artifact you control",
    "non_aura_enchantment": r"target non-aura enchantment card from your graveyard",
    "enchantment_creature": r"enchantment creatures you control",
    "creature_mv4_plus": r"creature spell you cast with mana value 4 or greater has blitz",
    "animate_mv4_plus": (
        r"non-equipment artifact and non-aura enchantment you control "
        r"with mana value 4 or greater"
    ),
}


_CAST_REQUIREMENTS = {
    "artifact": re.compile(r"\bwhenever you cast an artifact spell\b"),
    "historic": re.compile(r"\bcast a historic spell\b"),
}
_LAND_COMPATIBLE_REQUIREMENTS = {
    "artifact": re.compile(r"\bor (?:an|another) artifact you control enters\b"),
    "historic": re.compile(r"\bplay (?:a|another) historic land\b"),
}
EVENT_SCOPE_CHANNELS = frozenset(_CAST_REQUIREMENTS)


def demand_event_scope(
    channel: str, evidence: str, demand_rule: re.Pattern[str]
) -> Literal["cast", "land-compatible"] | None:
    """Classify a recognized demand as cast-only or compatible with a land."""
    cast = _CAST_REQUIREMENTS.get(channel)
    if cast is None:
        return None
    text = re.sub(r'\([^()]*\)|"[^"]*"', "", evidence.lower()).strip()
    if not demand_rule.search(text):
        return None
    if not cast.search(text) or _LAND_COMPATIBLE_REQUIREMENTS[channel].search(text):
        return "land-compatible"
    # Independent demand text on the same line can still accept lands.
    if demand_rule.search(cast.sub("", text)):
        return "land-compatible"
    return "cast"


def covers_party(roles_by_card: dict[str, set[str]]) -> bool:
    """Assign each distinct name at most once, even when it has multiple roles."""
    possible = {frozenset()}
    for roles in roles_by_card.values():
        possible |= {filled | {role} for filled in possible for role in roles & PARTY}
        if frozenset(PARTY) in possible:
            return True
    return False

"""Restrictions for potential links and commander theme attribution."""

import re
from collections.abc import Sequence
from dataclasses import dataclass, field

from app.card_intel.signals import DEMAND_RULES, Profile


@dataclass
class Restrictions:
    self_givers: set[str] = field(default_factory=set)
    self_receivers: set[str] = field(default_factory=set)
    generic_outlets: set[str] = field(default_factory=set)


def link_constraints(profiles: Sequence[Profile]) -> Restrictions:
    restrictions = Restrictions()
    for card in profiles:
        for signal in card.signals:
            text = signal.evidence.lower()
            if signal.channel == "creature_token" and signal.direction == "uses":
                if not DEMAND_RULES["creature_token"].search(text):
                    restrictions.generic_outlets.add(card.name)
            if signal.channel != "counter":
                continue
            short = card.name.split(" // ")[0].split(",")[0].lower()
            own = rf"(?:this (?:creature|permanent)|{re.escape(short)})(?=[., ]|$)"
            if signal.direction == "provides" and re.search(rf"\+1/\+1 counters? on {own}", text):
                restrictions.self_givers.add(card.name)
            if signal.direction == "uses" and re.search(
                rf"\+1/\+1 counters? (?:are|is) put on {own}", text
            ):
                restrictions.self_receivers.add(card.name)
    return restrictions

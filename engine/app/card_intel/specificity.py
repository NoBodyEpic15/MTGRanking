"""Restrictions for potential links and commander theme attribution."""

import re
from collections.abc import Sequence
from dataclasses import dataclass, field

from app.card_intel.requirements import EVENT_SCOPE_CHANNELS, demand_event_scope
from app.card_intel.signals import DEMAND_RULES, Profile

_LIBRARY_EXILE = re.compile(
    r"when(?:ever)? .+? enters(?: the battlefield)?, exile all cards from your library\."
)


@dataclass
class Restrictions:
    self_givers: set[str] = field(default_factory=set)
    self_receivers: set[str] = field(default_factory=set)
    generic_outlets: set[str] = field(default_factory=set)
    land_supplies: set[tuple[str, str]] = field(default_factory=set)
    cast_only_demands: set[tuple[str, str]] = field(default_factory=set)
    library_exile_demands: set[tuple[str, str]] = field(default_factory=set)

    def permits(self, source: str, target: str, channel: str) -> bool:
        if channel == "counter" and source in self.self_givers and target in self.self_receivers:
            return False
        if (target, channel) in self.library_exile_demands:
            return False
        return not (
            (source, channel) in self.land_supplies and (target, channel) in self.cast_only_demands
        )


def link_constraints(profiles: Sequence[Profile]) -> Restrictions:
    restrictions = Restrictions()
    land_compatible_demands: set[tuple[str, str]] = set()
    for card in profiles:
        for signal in card.signals:
            text = signal.evidence.lower()
            key = (card.name, signal.channel)
            if signal.direction == "provides" and signal.origin == "type":
                printed_types = text.partition("—")[0].split()
                if signal.channel in EVENT_SCOPE_CHANNELS and "land" in printed_types:
                    restrictions.land_supplies.add(key)
            elif signal.direction == "uses":
                if signal.channel in EVENT_SCOPE_CHANNELS:
                    rule = DEMAND_RULES[signal.channel]
                    if demand_event_scope(signal.channel, text, rule) == "cast":
                        restrictions.cast_only_demands.add(key)
                    else:
                        land_compatible_demands.add(key)
                if signal.channel == "blink":
                    clause = re.sub(r'\([^()]*\)|"[^"]*"', "", text).strip()
                    if _LIBRARY_EXILE.fullmatch(clause):
                        restrictions.library_exile_demands.add(key)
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
    restrictions.cast_only_demands.difference_update(land_compatible_demands)
    return restrictions

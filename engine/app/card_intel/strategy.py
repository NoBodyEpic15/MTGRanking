"""Directed evidence graph. Distinct card names, never a power or win estimator."""

from collections import Counter, defaultdict
from collections.abc import Sequence

from pydantic import BaseModel

from app.card_intel.requirements import covers_party
from app.card_intel.signals import Profile, profile
from app.card_intel.specificity import link_constraints
from app.importers.models import ResolvedDeckCard

FAMILY = {
    "party_member": "party",
    "outlaw": "outlaws",
    "creature_mv4_plus": "blitz",
    "animate_mv4_plus": "animate_artifacts_enchantments",
    "noncreature_artifact": "artifacts",
    "non_aura_enchantment": "enchantments",
    "enchantment_creature": "enchantments",
    "planeswalker": "planeswalkers",
    "legendary_creature": "legendary_creatures",
    "mill_event": "mill",
    "large_colorless": "big_colorless",
    "venture": "dungeons",
    "historic_3": "historic",
    "artifact_creature": "artifacts",
    "vehicle": "vehicles",
    "exile_cast": "exile_cast",
    "mutate": "mutate",
    "cheat_target": "polymorph",
    "sacrifice_creature": "aristocrats",
    "creature_token": "tokens",
    "artifact_token": "artifacts",
    "sacrifice_artifact": "artifacts",
    "artifact": "artifacts",
    "token": "tokens",
    "equipment": "equipment",
    "aura": "auras",
    "enchantment": "enchantments",
    "blink": "blink",
    "extra_land": "landfall",
    "self_mill": "graveyard",
    "graveyard_return": "graveyard",
    "counter": "counters",
    "draw": "extra_draw",
    "discard": "discard",
    "life_gain": "lifegain",
    "cycling": "cycling",
    "instant": "spellslinger",
    "sorcery": "spellslinger",
    "copy_spell": "spellslinger",
    "noncreature": "noncreature",
    "x_spell": "x_spells",
}


class Link(BaseModel):
    source: str
    target: str
    channel: str


class Strategy(BaseModel):
    archetype: str
    commanders: list[str]
    direct_support: list[str]
    support: list[str]
    recipients: list[str]
    edge_count: int
    untruncated_edge_count: int
    truncated_link_count: int


class Intelligence(BaseModel):
    profiles: list[Profile]
    strategies: list[Strategy]
    links: list[Link]
    total_links: int
    skipped: list[str]


def graph(profiles: Sequence[Profile], limit: int | None = 120) -> Intelligence:
    if limit is not None and limit < 0:
        raise ValueError("Negative edge limit")
    profiles = sorted(profiles, key=lambda p: (not p.commander, p.name))
    leaders = {p.name for p in profiles if p.commander}
    supplies = defaultdict(set)
    demands = defaultdict(set)
    party_roles = defaultdict(set)
    full_party = set()
    for p in profiles:
        for signal in p.signals:
            side = supplies if signal.direction == "provides" else demands
            side[signal.channel].add(p.name)
            if signal.channel.startswith("party_role:"):
                party_roles[p.name].add(signal.channel.split(":")[1])
            if signal.channel == "party_member" and "full party" in signal.evidence.lower():
                full_party.add(p.name)
    restrictions = link_constraints(profiles)
    edges = set()
    groups = defaultdict(set)
    anchors_by_family = defaultdict(lambda: defaultdict(set))
    for channel in supplies.keys() & demands.keys():
        for source in supplies[channel]:
            for target in demands[channel] - {source}:
                if (
                    channel == "counter"
                    and source in restrictions.self_givers
                    and target in restrictions.self_receivers
                ):
                    continue
                edges.add((source, target, channel))
                family = FAMILY.get(channel, channel)
                groups[family].add((source, target))
                # A creature token can pay a generic sacrifice cost. This alone
                # says little about whether the commander rewards tokens.
                if (
                    channel == "creature_token"
                    and target in restrictions.generic_outlets
                    and target not in supplies["creature_token"]
                ):
                    continue
                if target in leaders and source not in leaders:
                    anchors_by_family[family][target].add(source)
                if (
                    source in leaders
                    and target not in leaders
                    and channel
                    in {
                        "token",
                        "creature_token",
                        "counter",
                        "blink",
                        "sacrifice_creature",
                        "extra_land",
                        "exile_cast",
                        "self_mill",
                    }
                ):
                    anchors_by_family[family][source].add(target)
    ranked = sorted(edges, key=lambda e: (not bool(leaders.intersection(e[:2])), e[2], e[0], e[1]))
    preview = ranked[:limit]
    totals = Counter(FAMILY.get(c, c) for _, _, c in ranked)
    visible = Counter(FAMILY.get(c, c) for _, _, c in preview)
    strategies = []
    for archetype, pairs in groups.items():
        involved = {n for pair in pairs for n in pair}
        neighbors = anchors_by_family[archetype]
        anchors = {name for name, cards in neighbors.items() if len(cards) >= 3}
        if archetype == "party":
            # Keep candidate links even when distinct roles cannot be assigned.
            anchors = {
                name
                for name in anchors
                if name not in full_party
                or covers_party({card: party_roles[card] for card in neighbors[name] | leaders})
            }
        direct = {card for name in anchors for card in neighbors[name]}
        support = involved - leaders
        recipients = {b for a, b in pairs}
        # A lone incidental pair is still inspectable, but is not a deck theme.
        if len(support) < 3 or (not anchors and (len(recipients) < 2 or len(support) < 6)):
            continue
        strategies.append(
            Strategy(
                archetype=archetype,
                commanders=sorted(anchors),
                direct_support=sorted(direct),
                support=sorted(support),
                recipients=sorted(recipients),
                edge_count=len(pairs),
                untruncated_edge_count=totals[archetype],
                truncated_link_count=totals[archetype] - visible[archetype],
            )
        )
    strategies.sort(key=lambda s: (-len(s.direct_support), -len(s.support), s.archetype))
    return Intelligence(
        profiles=profiles,
        strategies=strategies,
        links=[Link(source=a, target=b, channel=c) for a, b, c in preview],
        total_links=len(edges),
        skipped=[],
    )


def inspect_deck(
    commanders: Sequence[ResolvedDeckCard], mainboard: Sequence[ResolvedDeckCard]
) -> Intelligence:
    by_name = {}
    skipped = set()
    for zone, is_cmd in ((commanders, True), (mainboard, False)):
        for entry in zone:
            name = entry.name or entry.input_name
            if not entry.resolved:
                skipped.add(name)
            elif name not in by_name:
                by_name[name] = profile(entry.model_dump(), is_cmd)
    result = graph(list(by_name.values()))
    result.skipped = sorted(skipped)
    return result

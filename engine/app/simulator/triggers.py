"""Small opt-in event vocabulary for the sequencing lab. No analyzer dependencies."""

import re
from dataclasses import dataclass
from math import ceil

from .base import Card
from .land_entry import LandEntry, land_entry
from .sequencing import Pilot, match_sources


@dataclass(frozen=True)
class Effect:
    event: str
    outcome: str
    count: int
    evidence: str


@dataclass(frozen=True)
class Rules:
    kinds: frozenset[str]
    effects: tuple[Effect, ...] = ()
    land: LandEntry | None = None


@dataclass(frozen=True)
class Fired:
    turn: int
    path: tuple[str, ...]
    effect: Effect
    amount: int


TOKEN = re.compile(
    r"create (a|an|two|three|four) [1-9]\d*/[1-9]\d* [a-z -]+ creature tokens?"
    r"(?: with (?:flying|vigilance|haste|lifelink|menace|reach|deathtouch|trample))?\."
)
CAST = {
    "whenever you cast a creature spell": "creature",
    "whenever you cast an enchantment spell": "enchantment",
    "whenever you cast an artifact spell": "artifact",
    "whenever you cast a noncreature spell": "noncreature",
    "whenever you cast an instant or sorcery spell": "instant_sorcery",
    "whenever you cast a spell": "spell",
}
ENTRY = {
    "whenever another creature enters",
    "whenever another creature you control enters",
    "whenever a creature you control enters",
}


PERMANENT_EVENTS = {
    "whenever a land you control enters": "landfall",
    "whenever a land enters the battlefield under your control": "landfall",
    "whenever an enchantment you control enters": "enchantment_entry",
    "whenever this enchantment or another enchantment you control enters": "enchantment_entry",
    "whenever this creature or another enchantment you control enters": "self_or_enchantment",
    "whenever an artifact you control enters": "artifact_entry",
    "whenever another artifact you control enters": "other_artifact",
}


def compile_rules(name: str, type_line: str, text: str, *, extended=False) -> Rules:
    """Match complete simple clauses. Conditional, variable and target effects stay unknown."""
    types = set(type_line.lower().split("//")[0].split("—")[0].split())
    if extended and "land" in types:
        return Rules(frozenset(), land=land_entry(type_line, text))
    if not types or "land" in types:
        return Rules(frozenset())
    kinds = types | {"spell"}
    if "creature" not in types:
        kinds.add("noncreature")
    if types & {"instant", "sorcery"}:
        kinds.add("instant_sorcery")
    first = name.split(" // ")[0].lower()
    self_names = {first, first.split(",")[0], "this creature", "this enchantment", "this artifact"}
    lines = text.split("//")[0].strip().splitlines()
    effects = []
    for line in lines:
        lower = line.strip().lower()
        if extended:
            lower = re.sub(r"^(?:landfall|constellation) — ", "", lower)
        if "instant_sorcery" in kinds:
            if len(lines) != 1:
                continue
            event, action = "resolve", lower
        else:
            prefix, _, action = lower.partition(", ")
            if prefix == "whenever you gain life":
                if action == "each opponent loses 1 life.":
                    effects.append(Effect("gain", "loss_each", 1, line))
                continue
            if extended and prefix in PERMANENT_EVENTS:
                event = PERMANENT_EVENTS[prefix]
            elif prefix in ENTRY:
                event = "another" if "another" in prefix else "enter"
            elif prefix in CAST:
                event = CAST[prefix]
            elif prefix in {f"when {n} enters" for n in self_names}:
                event = "resolve"
            else:
                continue
        if extended and "instant_sorcery" not in kinds:
            if action in (
                "draw a card.",
                "you may draw a card.",
                "you gain 1 life and draw a card.",
            ):
                if action.startswith("you gain"):
                    effects.append(Effect(event, "life", 1, line))
                effects.append(Effect(event, "draw", 1, line))
                continue
            life = re.fullmatch(r"you (?:may )?gain (\d+) life\.", action)
            if life:
                effects.append(Effect(event, "life", int(life[1]), line))
                continue
            if event == "landfall" and action in {"add one mana of any color.", "add {c}{c}."}:
                outcome = "colorless" if action == "add {c}{c}." else "any_color"
                effects.append(Effect(event, outcome, 2 if outcome == "colorless" else 1, line))
                continue
        token = TOKEN.fullmatch(action)
        if token and event not in {"enter", "another"}:
            n = {"a": 1, "an": 1, "two": 2, "three": 3, "four": 4}[token[1]]
            if extended and "artifact creature token" in action:
                if event in {"artifact_entry", "other_artifact"}:
                    continue
                effects.append(Effect(event, "artifact_tokens", n, line))
            elif not (extended and "enchantment creature token" in action):
                effects.append(Effect(event, "tokens", n, line))
        elif event != "resolve":
            if action in ("draw a card.", "you may draw a card."):
                effects.append(Effect(event, "draw", 1, line))
            elif action in ("you gain 1 life.", "you may gain 1 life."):
                effects.append(Effect(event, "life", 1, line))
            elif any(action == f"{n} deals 1 damage to each opponent." for n in self_names):
                effects.append(Effect(event, "damage_each", 1, line))
    return Rules(frozenset(kinds), tuple(effects))


def deck_rules(entries, *, extended=False):
    return {
        c.name: compile_rules(c.name, c.type_line, c.oracle_text, extended=extended)
        for c in entries
        if c.resolved and c.name
    }


EMPTY = Rules(frozenset())


def benefits(setup: Rules, follow: Rules) -> bool:
    """Can playing setup first cause an additional observed effect on follow?"""
    for effect in setup.effects:
        if (
            effect.event in {"enchantment_entry", "self_or_enchantment"}
            and "enchantment" in follow.kinds
        ):
            return True
        if effect.event in {"artifact_entry", "other_artifact"} and "artifact" in follow.kinds:
            return True
        if effect.event in follow.kinds:
            return True
        if effect.event in {"enter", "another"} and (
            "creature" in follow.kinds
            or any(
                e.event == "resolve" and e.outcome in {"tokens", "artifact_tokens"}
                for e in follow.effects
            )
        ):
            return True
    return False


def reserve(pool, costs):
    """Allocate all pips jointly, then generic costs. Return remaining mana per step."""
    total = sum(max(ceil(c.cmc), len(c.pips)) + tax for c, tax in costs)
    if total > len(pool) or any(not c.mana_supported for c, _ in costs):
        return None
    used = match_sources(pool, tuple(p for c, _ in costs for p in c.pips))
    if used is None:
        return None
    spare = iter(i for i in range(len(pool)) if i not in used)
    spent = set()
    paid = 0
    steps = []
    for card, tax in costs:
        paid += len(card.pips)
        spent.update(i for i, pip in used.items() if pip < paid)
        generic = max(0, ceil(card.cmc) - len(card.pips)) + tax
        spent.update(next(spare) for _ in range(generic))
        steps.append([source for i, source in enumerate(pool) if i not in spent])
    return steps


def creates_on_cast(setup, follow):
    return any(
        e.event in follow.kinds and e.outcome in {"tokens", "artifact_tokens"}
        for e in setup.effects
    )


def sees_entry(rules):
    return any(e.event in {"enter", "another"} for e in rules.effects)


class TriggerPilot(Pilot):
    """Both policies use the same event model and candidate pool."""

    def __init__(self, deck, rng, rules: dict[str, Rules], *, plan: bool):
        super().__init__(deck, rng)
        self.rules = rules
        self.plan = plan
        self.pending = []
        self.reorders = 0
        self.permanents: list[Card] = []
        self.plays: list[tuple[int, str]] = []
        self.fired: list[Fired] = []
        self.tokens = 0

    def priority(self, c, t):
        base = super().priority(c, t)
        return base or (4 if self.rules.get(c.name, EMPTY).effects else 0)

    def choose(self, ranked):
        if self.pending:
            card, after = self.pending.pop(0)
            if any(c is card for _, _, c in ranked):
                return card, after
            self.pending.clear()
        choice = super().choose(ranked)
        if not self.plan or choice is None:
            return choice
        follow, available = choice
        target = self.rules.get(follow.name, EMPTY)
        ready = [
            (c, self.rules.get(c.name, EMPTY))
            for _, _, c in ranked
            if c is not follow and c.cmc <= len(available)
        ]
        token_cast = any(
            creates_on_cast(self.rules.get(c.name, EMPTY), target)
            for c in self.board + self.permanents
        )

        def orders():
            for maker, source in ready:
                if creates_on_cast(source, target):
                    for watcher, listener in ready:
                        if maker is not watcher and sees_entry(listener):
                            yield watcher, maker, follow
            for candidate, setup in ready:
                if benefits(target, setup):
                    continue
                if benefits(setup, target) or (token_cast and sees_entry(setup)):
                    yield candidate, follow

        for order in orders():
            costs = [
                (c, 2 * self.casts.get(c.name, 0) if c in self.commanders else 0) for c in order
            ]
            payments = reserve(self.pool, costs)
            if payments is not None:
                self.pending = list(zip(order, payments, strict=True))
                self.reorders += 1
                return self.pending.pop(0)
        return choice

    def disrupt(self, wipe=False):
        if wipe:
            self.tokens = 0
        return super().disrupt(wipe)

    def before_resolve(self, card, turn):
        self.plays.append((turn, card.name))
        self.dispatch(card, turn)

    def dispatch(self, card, turn):
        active = self.board + self.permanents
        rules = self.rules.get(card.name, EMPTY)

        def fire(effect, path, times=1):
            amount = effect.count * times
            self.fired.append(Fired(turn, path, effect, amount))
            if effect.outcome == "draw":
                self.draw(amount)
                self.drawn += amount
            elif effect.outcome == "life":
                self.life += amount
                # One gain event per creature, not a single combined gain.
                for permanent in active:
                    for drain in self.rules.get(permanent.name, EMPTY).effects:
                        if drain.event == "gain":
                            fire(drain, (*path, permanent.name), times)
            elif effect.outcome in {"colorless", "any_color"}:
                self.pool.extend(["C" if effect.outcome == "colorless" else "WUBRG"] * amount)
            elif effect.outcome in {"tokens", "artifact_tokens"}:
                self.tokens += amount
                enters(
                    path,
                    amount,
                    {"creature", "artifact"}
                    if effect.outcome == "artifact_tokens"
                    else {"creature"},
                )

        def enters(path, count, kinds, entering=None):
            for source in active:
                same = source is entering
                for e in self.rules.get(source.name, EMPTY).effects:
                    if (
                        (e.event == "enter" and "creature" in kinds)
                        or (e.event == "another" and not same and "creature" in kinds)
                        or (e.event == "artifact_entry" and "artifact" in kinds)
                        or (e.event == "other_artifact" and not same and "artifact" in kinds)
                        or (e.event == "enchantment_entry" and "enchantment" in kinds)
                        or (e.event == "self_or_enchantment" and (same or "enchantment" in kinds))
                        or (e.event == "landfall" and "land" in kinds)
                    ):
                        fire(e, (*path, source.name), count)

        if card.land:
            enters((card.name,), 1, {"land"}, card)
            return
        # Cast triggers precede the spell entering. Generated tokens are never cast.
        for source in active:
            for e in self.rules.get(source.name, EMPTY).effects:
                if e.event in rules.kinds:
                    fire(e, (card.name, source.name))
        if card.creature:
            active.append(card)
        elif rules.effects and "instant_sorcery" not in rules.kinds:
            active.append(card)
            if card not in self.commanders:
                self.permanents.append(card)
        if "instant_sorcery" not in rules.kinds:
            enters((card.name,), 1, rules.kinds, card)
        for e in rules.effects:
            if e.event == "resolve":
                fire(e, (card.name,))

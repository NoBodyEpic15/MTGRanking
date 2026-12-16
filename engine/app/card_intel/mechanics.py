"""Experimental, face-local rules with exact evidence. No game state or predictions."""

import re
from dataclasses import dataclass, replace
from typing import Literal

from .sacrifice import Sacrifice, parse_sacrifice

COLORS = "WUBRG"
MANA = r"(?:\{(?:[WUBRGC]|\d{1,2})\})+"
AMOUNTS = {"a card": 1, "two cards": 2, "three cards": 3}


@dataclass(frozen=True)
class Cost:
    mana: str = ""
    tap: bool = False
    sacrifice_self: bool = False
    choice: Sacrifice | None = None


@dataclass(frozen=True)
class Spending:
    spells: tuple[str, ...] = ()
    abilities: tuple[str, ...] = ()

    def permits(self, kinds: set[str], *, activation: bool) -> bool:
        allowed = self.abilities if activation else self.spells
        return "*" in allowed or bool(kinds.intersection(allowed))


ARTIFACT = Spending(("artifact",), ("artifact",))
SPENDING = {
    "cast a creature spell": Spending(("creature",)),
    "cast creature spells": Spending(("creature",)),
    "cast an artifact spell": Spending(("artifact",)),
    "cast an instant or sorcery spell": Spending(("instant", "sorcery")),
    "activate abilities": Spending(abilities=("*",)),
    "activate abilities of artifacts": Spending(abilities=("artifact",)),
    "cast artifact spells or activate abilities of artifacts": ARTIFACT,
    "cast an artifact spell or activate an ability of an artifact source": ARTIFACT,
    "cast an artifact spell or activate an ability": Spending(("artifact",), ("*",)),
}


@dataclass(frozen=True)
class Mana:
    symbols: str
    restriction: Literal["fixed", "any_color", "identity", "choose_one"] = "fixed"
    spending: Spending | None = None


@dataclass(frozen=True)
class EntersTapped:
    pass


@dataclass(frozen=True)
class Draw:
    count: int


@dataclass(frozen=True)
class Modifier:
    power: int
    toughness: int


@dataclass(frozen=True)
class Attach:
    target: Literal["controlled_creature"] = "controlled_creature"


@dataclass(frozen=True)
class Ability:
    kind: Literal["activate", "equipped_dies", "continuous", "equip", "entry"]
    cost: Cost
    effect: Mana | Draw | Modifier | Attach | EntersTapped
    evidence: str


# These keywords have no effect on the combat-free lab actions currently modeled.
_COMBAT_KEYWORDS = (
    "deathtouch", "double strike", "first strike", "flying", "lifelink",
    "menace", "reach", "trample", "vigilance",
)
_COMBAT_KEYWORD_LIST = "|".join(_COMBAT_KEYWORDS)
_COMBAT_LINE = re.compile(
    rf"(?:{_COMBAT_KEYWORD_LIST})(?:, (?:{_COMBAT_KEYWORD_LIST}))*(?: \([^()]*\))?",
    re.I,
)
_BASIC_MANA = {"Plains": "W", "Island": "U", "Swamp": "B", "Mountain": "R", "Forest": "G"}
_BASIC_TYPE = re.compile(r"Basic (?:Snow )?Land — (Plains|Island|Swamp|Mountain|Forest)")
_EQUIP = re.compile(
    rf"Equip (?P<cost>{MANA})(?: \((?P=cost): Attach to target creature you control\. "
    r"Equip only as a sorcery\.\))?"
)

_SCRY_ACTION = re.compile(
    r"Scry (?:[1-9]\d*)\."
    r"(?: \(Look at the top card of your library\. "
    r"You may put that card on the bottom\.\))?"
)
_MANA_WITH_DAMAGE = re.compile(r"(Add .+?\.) This land deals [1-9]\d* damage to you\.")


def _unmodeled_optional_activation(line: str) -> bool:
    # Only complete, voluntary actions may be left out when the caller chooses
    # a different modeled ability. An unmodeled effect is never executable.
    prefix, sep, action = line.partition(": ")
    if not sep or not activation_cost(line, prefix):
        return False
    if _SCRY_ACTION.fullmatch(action):
        return True
    damage = _MANA_WITH_DAMAGE.fullmatch(action)
    return bool(damage and isinstance(effect_of(damage[1]), Mana))


@dataclass(frozen=True)
class Face:
    name: str
    type_line: str
    mana_cost: str | None
    abilities: tuple[Ability, ...]
    unknown: tuple[str, ...]

    @property
    def blocking_text(self) -> tuple[str, ...]:
        """Retain unknown text for inspection and classify its impact on this lab."""
        return tuple(
            line
            for line in self.unknown
            if not _COMBAT_LINE.fullmatch(line) and not _unmodeled_optional_activation(line)
        )


def effect_of(action: str):
    base, sep, restriction = action.partition(" Spend this mana only to ")
    if sep:
        if not restriction.endswith("."):
            return None
        spending = SPENDING.get(restriction[:-1])
        effect = effect_of(base)
        return replace(effect, spending=spending) if spending and isinstance(effect, Mana) else None
    fixed = re.fullmatch(r"Add ((?:\{[WUBRGC]\})+)\.", action)
    if fixed:
        return Mana("".join(re.findall(r"[WUBRGC]", fixed[1])))
    if re.fullmatch(r"Add \{[WUBRGC]\}(?:, \{[WUBRGC]\})*,? or \{[WUBRGC]\}\.", action):
        return Mana("".join(re.findall(r"[WUBRGC]", action)), "choose_one")
    if action == "Add one mana of any color.":
        return Mana("", "any_color")
    if action == "Add one mana of any color in your commander's color identity.":
        return Mana("", "identity")
    if action.startswith("Draw ") and action.endswith(".") and action[5:-1] in AMOUNTS:
        return Draw(AMOUNTS[action[5:-1]])
    return None


def activation_cost(line: str, prefix: str) -> Cost | None:
    parts = prefix.split(", ")
    mana = parts.pop(0) if re.fullmatch(MANA, parts[0]) else ""
    tap = bool(parts and parts[0] == "{T}")
    if tap:
        parts.pop(0)
    if not parts:
        return Cost(mana, tap) if mana or tap else None
    if len(parts) != 1:
        return None
    if re.fullmatch(r"Sacrifice this (?:artifact|creature|permanent|land)", parts[0]):
        return Cost(mana, tap, sacrifice_self=True)
    choice = parse_sacrifice(line)
    if choice and choice.actor == "controller" and choice.timing == "activate":
        return Cost(mana, tap, choice=choice)
    return None


def parse_line(line: str) -> Ability | None:
    if equip := _EQUIP.fullmatch(line):
        return Ability("equip", Cost(equip["cost"]), Attach(), line)
    if line in {"This land enters tapped.", "This artifact enters tapped."}:
        return Ability("entry", Cost(), EntersTapped(), line)
    prefix, sep, action = line.partition(": ")
    if sep:
        cost = activation_cost(line, prefix)
        effect = effect_of(action)
        if cost and effect:
            return Ability("activate", cost, effect, line)
        return None
    if m := re.fullmatch(r"Equipped creature gets ([+-]\d+)/([+-]\d+)\.", line):
        return Ability("continuous", Cost(), Modifier(int(m[1]), int(m[2])), line)
    if m := re.fullmatch(
        r"Whenever equipped creature dies, draw (a card|two cards|three cards)\.", line
    ):
        return Ability("equipped_dies", Cost(), Draw(AMOUNTS[m[1]]), line)
    return None


def describe(card: dict) -> tuple[Face, ...]:
    result = []
    for face in card.get("card_faces") or [card]:
        abilities, unknown = [], []
        text = face.get("oracle_text") or ""
        basic = _BASIC_TYPE.fullmatch(face["type_line"])
        if basic:
            mana = _BASIC_MANA[basic[1]]
            instruction = f"{{T}}: Add {{{mana}}}."
            if not text.strip() or text.strip() == f"({instruction})":
                ability = Ability("activate", Cost(tap=True), Mana(mana), text or instruction)
                abilities.append(ability)
                text = ""
        for raw in text.splitlines():
            line = raw.strip()
            if not line:
                continue
            if ability := parse_line(line):
                abilities.append(ability)
            else:
                unknown.append(line)
        result.append(
            Face(
                face["name"],
                face["type_line"],
                face.get("mana_cost"),
                tuple(abilities),
                tuple(unknown),
            )
        )
    return tuple(result)

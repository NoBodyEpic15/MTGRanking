"""One battlefield target. Unknown qualifiers reject the entire instruction."""

import re
from dataclasses import dataclass
from typing import Literal

from .mechanics import Modifier


@dataclass(frozen=True)
class Target:
    kinds: tuple[str, ...]
    excluded: str | None = None
    own_only: bool = False

    def accepts(self, kinds: set[str], *, controlled: bool) -> bool:
        if self.own_only and not controlled:
            return False
        return self.excluded not in kinds and bool(kinds.intersection(self.kinds))


@dataclass(frozen=True)
class Move:
    operation: Literal["destroy", "exile", "return"]


PERMANENTS = ("artifact", "battle", "creature", "enchantment", "land", "planeswalker")
SUBJECTS = {
    **{kind: Target((kind,)) for kind in PERMANENTS},
    "permanent": Target(PERMANENTS),
    "creature you control": Target(("creature",), own_only=True),
    "nonland permanent": Target(PERMANENTS, excluded="land"),
    "nonartifact creature": Target(("creature",), excluded="artifact"),
}


def subject(words: str) -> Target | None:
    if words in SUBJECTS:
        return SUBJECTS[words]
    options = words.split(" or ")
    if len(options) == 2 and all(kind in PERMANENTS for kind in options):
        return Target(tuple(options))
    return None


def targeted(clause: str) -> tuple[Target, Move | Modifier] | None:
    """Exactly one complete instruction, without the sentence delimiter."""
    if m := re.fullmatch(r"(Destroy|Exile) target (.+)", clause):
        selector = subject(m[2])
        if selector:
            return selector, Move("destroy" if m[1] == "Destroy" else "exile")
    if m := re.fullmatch(r"Return target (.+) to its owner's hand", clause):
        selector = subject(m[1])
        if selector:
            return selector, Move("return")
    if m := re.fullmatch(
        r"Target (creature(?: you control)?) gets ([+-]\d+)/([+-]\d+) until end of turn", clause
    ):
        return SUBJECTS[m[1]], Modifier(int(m[2]), int(m[3]))
    return None

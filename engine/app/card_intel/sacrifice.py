"""Printed single-permanent sacrifices. Preserve alternatives as one decision."""

import re
from dataclasses import dataclass
from typing import Literal

Timing = Literal["cast", "activate", "kicker", "resolution"]
Kind = Literal["artifact", "creature", "enchantment", "land"]


@dataclass(frozen=True)
class Sacrifice:
    actor: Literal["controller", "each_opponent", "target_opponent"]
    timing: Timing
    kinds: tuple[Kind, ...]
    another: bool
    optional: bool
    prefix: str
    evidence: str

    def candidates(self, available: dict[str, set[str]], *, source_id: str) -> set[str]:
        """IDs of sacrificable permanents controlled by the acting player, after restrictions.

        The caller checks timing, payment of other costs and trigger conditions.
        For opponent clauses the caller supplies the opponent's permanents.
        """
        return {
            uid
            for uid, types in available.items()
            if (not self.another or uid != source_id) and not types.isdisjoint(self.kinds)
        }


KIND = r"artifact|creature|enchantment|land"
ACTION = rf"(?P<article>another|an?) (?P<first>{KIND})(?: or (?P<second>{KIND}))?"
# Match only a complete cost or instruction. A trailing qualifier can change eligibility.
PATTERNS = (
    ("cast", r"As an additional cost to cast this spell, sacrifice ", r"\."),
    ("activate", r"(?:\{[WUBRGCST0-9]+\}(?:, )?)*Sacrifice ", r": "),
    ("kicker", r"Kicker—Sacrifice ", r"\."),
    (
        "resolution",
        r"(?:When this (?:creature|artifact|enchantment) enters, |"
        r"Whenever this (?:creature|Vehicle) attacks, )?You may sacrifice ",
        r"\.",
    ),
    ("each_opponent", r"Each opponent sacrifices ", r"(?: of their choice)?\."),
    ("target_opponent", r"Target opponent sacrifices ", r"(?: of their choice)?\."),
)
RULES = tuple(
    (timing, re.compile(f"(?P<prefix>{prefix}){ACTION}{end}", re.I))
    for timing, prefix, end in PATTERNS
)


def parse_sacrifice(line: str) -> Sacrifice | None:
    for timing, pattern in RULES:
        if match := pattern.match(line.strip()):
            kinds = tuple(k.lower() for k in match.group("first", "second") if k)
            opponent = timing in {"each_opponent", "target_opponent"}
            return Sacrifice(
                timing if opponent else "controller",
                "resolution" if opponent else timing,
                kinds,
                match["article"].lower() == "another",
                timing in {"kicker", "resolution"},
                match["prefix"],
                line,
            )
    return None

"""Printed single-permanent sacrifices. Preserve alternatives as one decision."""

import re
from dataclasses import dataclass, replace
from typing import Literal

Timing = Literal["cast", "activate", "kicker", "resolution"]
Kind = Literal["artifact", "creature", "enchantment", "land"]


@dataclass(frozen=True)
class Sacrifice:
    actor: Literal[
        "controller",
        "each_opponent",
        "target_opponent",
        "each_player",
        "target_player",
        "any_player",
        "opponents_only",
        "each_other",
    ]
    timing: Timing
    kinds: tuple[Kind, ...]
    another: bool
    optional: bool
    prefix: str
    evidence: str
    other_only_kinds: tuple[Kind, ...] = ()

    @property
    def controller_can_participate(self) -> bool:
        """Broad possibility used for review, including self-targeting and shared payments."""
        return self.actor in {"controller", "any_player", "each_player", "target_player"}

    def candidates(self, available: dict[str, set[str]], *, source_id: str) -> set[str]:
        """IDs of sacrificable permanents controlled by the acting player, after restrictions.

        The caller checks timing, payment of other costs and trigger conditions.
        For opponent clauses the caller supplies the opponent's permanents.
        """
        allowed = set(self.kinds)
        self_allowed = set() if self.another else allowed.difference(self.other_only_kinds)
        return {
            uid
            for uid, types in available.items()
            if any(t.lower() in (self_allowed if uid == source_id else allowed) for t in types)
        }


KIND = r"artifact|creature|enchantment|land"
ACTION = (
    rf"(?P<article>another|an?) (?P<first>{KIND})"
    rf"(?: or (?:(?P<second_article>another|an?) )?(?P<second>{KIND}))?"
)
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
    (
        "own",
        r"(?:At the beginning of your upkeep, |When this creature enters, )?"
        r"(?:You )?Sacrifice ",
        r"\.",
    ),
    ("each_player", r"Each player sacrifices ", r"(?: of their choice)?\."),
    ("target_player", r"Target player sacrifices ", r"(?: of their choice)?\."),
    ("each_other", r"Each other player sacrifices ", r"(?: of their choice)?\."),
    ("each_opponent", r"Each opponent sacrifices ", r"(?: of their choice)?\."),
    ("target_opponent", r"Target opponent sacrifices ", r"(?: of their choice)?\."),
)
RULES = tuple(
    (timing, re.compile(f"(?P<prefix>{prefix}){ACTION}{end}", re.I))
    for timing, prefix, end in PATTERNS
)


def opponents_only(line: str) -> bool:
    return bool(
        re.search(
            r"\b(?:only (?:your |an )?opponents?|any opponent) "
            r"(?:may|can) activate this ability\b",
            line,
            re.I,
        )
    )


def parse_sacrifice(line: str) -> Sacrifice | None:
    for timing, pattern in RULES:
        if match := pattern.match(line.strip()):
            alternatives = [(match["first"].lower(), match["article"].lower())]
            if match["second"]:
                article = match["second_article"] or match["article"]
                alternatives.append((match["second"].lower(), article.lower()))
            kinds = tuple(dict.fromkeys(kind for kind, _ in alternatives))
            self_allowed = {kind for kind, article in alternatives if article != "another"}
            another = not self_allowed
            actor = timing if timing.startswith(("each_", "target_")) else "controller"
            if timing == "activate":
                if opponents_only(line):
                    actor = "opponents_only"
                elif "any player may activate" in line.lower():
                    actor = "any_player"
            return Sacrifice(
                actor,
                "resolution"
                if timing.startswith(("each_", "target_")) or timing == "own"
                else timing,
                kinds,
                another,
                timing in {"kicker", "resolution"},
                match["prefix"],
                line,
                tuple(kind for kind in kinds if kind not in self_allowed) if not another else (),
            )
    return None


@dataclass(frozen=True)
class SacrificeReview:
    choices: tuple[Sacrifice, ...]
    unparsed: tuple[str, ...]


def review_sacrifices(line: str) -> SacrificeReview:
    """Keep distinct actors for the cost and its result. Retain rejected fragments."""
    clean = re.sub(r'\([^()]*\)|"[^"]*"', "", line.replace("’", "'")).strip()
    if not re.search(r"\bsacrifices?\b", clean, re.I):
        return SacrificeReview((), ())
    choices, unknown = [], []
    cost, sep, body = clean.partition(": ")
    if sep and re.search(r"\bsacrifice\b", cost, re.I):
        choice = parse_sacrifice(clean)
        if choice and choice.timing == "activate":
            choices.append(replace(choice, evidence=line))
        else:
            unknown.append(cost)
    for clause in re.split(r"(?<=\.)\s+", body if sep else clean):
        if not re.search(r"\bsacrifices?\b", clause, re.I):
            continue
        # The trigger describes an event observed, never an additional payment.
        tail = re.sub(
            r"^(?:When|Whenever|At the beginning of) [^,]+, |^Otherwise, ", "", clause, flags=re.I
        )
        if not re.search(r"\bsacrifices?\b", tail, re.I):
            continue
        choice = parse_sacrifice(clause) or parse_sacrifice(tail)
        if choice:
            prefix = (
                clause[: -len(tail)]
                if tail != clause and not clause.lower().startswith(choice.prefix.lower())
                else ""
            )
            choices.append(replace(choice, evidence=line, prefix=prefix + choice.prefix))
        else:
            unknown.append(clause)
    return SacrificeReview(tuple(choices), tuple(unknown))

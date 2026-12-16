"""Conservative compilation of complete, narrowly supported instant and sorcery faces."""

import re
from dataclasses import dataclass

from .mechanics import MANA, Draw, Face, Modifier, describe, effect_of
from .sacrifice import Sacrifice, parse_sacrifice
from .targeting import Move, Target, targeted


@dataclass(frozen=True)
class Create:
    face: Face
    count: int
    power: int | None = None
    toughness: int | None = None


@dataclass(frozen=True)
class Spell:
    face: Face
    sacrifice: Sacrifice | None
    quantity: int
    discard_option: bool
    effects: tuple[Draw | Create | Move | Modifier, ...]
    evidence: str
    target: Target | None = None


TREASURE = describe(
    dict(
        name="Treasure",
        type_line="Token Artifact — Treasure",
        oracle_text="{T}, Sacrifice this artifact: Add one mana of any color.",
    )
)[0]
REMINDER = """ (It's an artifact with "{T}, Sacrifice this token: Add one mana of any color.")"""
PLURAL = """ (They're artifacts with "{T}, Sacrifice this token: Add one mana of any color.")"""
PAIR = re.compile(
    r"Create two ([1-9]\d*)/([1-9]\d*) (white|blue|black|red|green|colorless) "
    r"([A-Z][a-z]+) creature tokens\."
)


def effects(text: str) -> tuple[Draw | Create, ...] | None:
    first, join, rest = text.partition(" and create ")
    draw = effect_of(first + "." if join else first)
    if isinstance(draw, Draw):
        if not join:
            return (draw,)
        if rest in {"a Treasure token.", "a Treasure token." + REMINDER}:
            return (draw, Create(TREASURE, 1))
        if rest in {"two Treasure tokens.", "two Treasure tokens." + PLURAL}:
            return (draw, Create(TREASURE, 2))
    if m := PAIR.fullmatch(text):
        token = describe(dict(name=m[4], type_line="Token Creature — " + m[4]))[0]
        return (Create(token, 2, int(m[1]), int(m[2])),)
    return None


def compile_spell(card: dict) -> Spell | None:
    """Accept normalized, single-faced cards only. None means unsupported."""
    if card.get("card_faces") or "//" in card["name"]:
        return None
    face = describe(card)[0]
    if face.type_line not in {"Instant", "Sorcery"} or not re.fullmatch(MANA, face.mana_cost or ""):
        return None
    text = card.get("oracle_text") or ""
    lines = text.strip().splitlines()
    choice = None
    quantity = 0
    discard_option = False
    if not lines:
        return None
    if lines[0].startswith("As an additional cost to cast this spell, "):
        cost = lines[0]
        if cost == "As an additional cost to cast this spell, discard a card.":
            discard_option = True
        elif (
            cost
            == "As an additional cost to cast this spell, sacrifice an artifact or discard a card."
        ):
            choice = Sacrifice(
                "controller",
                "cast",
                ("artifact",),
                False,
                False,
                "As an additional cost to cast this spell, sacrifice ",
                cost,
            )
            quantity = 1
            discard_option = True
        elif cost == "As an additional cost to cast this spell, sacrifice two creatures.":
            choice = Sacrifice(
                "controller",
                "cast",
                ("creature",),
                False,
                False,
                "As an additional cost to cast this spell, sacrifice ",
                cost,
            )
            quantity = 2
        else:
            choice = parse_sacrifice(cost)
            if (
                not choice
                or choice.timing != "cast"
                or choice.another
                or cost.count(".") != 1
                or not cost.endswith(".")
            ):
                return None
            quantity = 1
        lines = lines[1:]
    body = " ".join(lines)
    # Keep token reminder text intact. Only split at supported sentence boundaries.
    actions = effects(body)
    if actions:
        return Spell(face, choice, quantity, discard_option, actions, text)
    if not body.endswith("."):
        return None
    clauses = body[:-1].split(". ")
    first = targeted(clauses[0])
    if not first:
        return None
    selector, action = first
    ordered = [action]
    for clause in clauses[1:]:
        draw = effect_of(clause + ".")
        if not isinstance(draw, Draw):
            return None
        ordered.append(draw)
    return Spell(face, choice, quantity, discard_option, tuple(ordered), text, selector)

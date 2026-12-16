"""Development checks of the targeted subset. Expectations transcribed from Oracle text."""

import csv
from collections import Counter
from dataclasses import replace
from pathlib import Path

from app.card_intel.mechanics import Modifier, describe
from app.simulator.mechanics_lab import Board, Permanent
from app.simulator.spell_lab import State, cast, counter, resolve

TYPES = (
    "artifact",
    "creature",
    "enchantment",
    "land",
    "planeswalker",
    "battle",
    "artifact creature",
    "artifact land",
)


def fixture(kind):
    face = describe(dict(name=kind, type_line=kind.title()))[0]
    return Permanent(face, 2 if "creature" in kind else None)


def allowed(label, kind):
    if label == "permanent":
        return True
    if label == "nonland permanent":
        return "land" not in kind
    if label == "nonartifact creature":
        return "creature" in kind and "artifact" not in kind
    return any(t in kind.split() for t in label.split("|"))


def run_case(spell, row, kind):
    obj = fixture(kind)
    objects = {"target": obj}
    cost = row["cost"]
    hand = (spell,)
    kwargs = {"target": "target", "sorcery_window": True}
    if cost == "discard":
        kwargs["discard"] = 1
        hand += (fixture("land").face,)
    elif cost:
        ids = ("p1", "p2") if cost == "double" else ("p1",)
        objects.update({uid: fixture("creature" if cost == "double" else cost) for uid in ids})
        kwargs["sacrifices"] = ids
    library = (fixture("artifact").face,)
    start = State(Board(objects, pool=row["pool"]), hand, library)
    if not allowed(row["target"], kind):
        try:
            cast(start, 0, **kwargs)
        except ValueError as err:
            if str(err) == "Illegal battlefield target":
                return False
            raise
        raise ValueError(f"Unexpected legal target {kind} for {row['name']}")

    pending, _ = cast(start, 0, **kwargs)
    if pending.board.pool or pending.hand or pending.board.objects != {"target": obj}:
        raise ValueError(f"Unpaid cost for {row['name']}")
    stopped = counter(pending, 0)
    if stopped.stack or stopped.board != pending.board or stopped.graveyard[-1] != spell:
        raise ValueError(f"Counter failed for {row['name']}")
    # Inject two response states. No object, or a fresh copy occupying the same slot.
    for replacement in ({}, {"target": fixture(kind)}):
        moved = replace(pending, board=replace(pending.board, objects=replacement))
        skipped, events = resolve(moved)
        if events != ("illegal_target",) or skipped != replace(stopped, board=moved.board):
            raise ValueError(f"Stale target on {row['name']}")
    end, _ = resolve(pending)
    action = row["effect"]
    bonus = Modifier(0, 0)
    if "/" in action:
        bonus = Modifier(*map(int, action.split("/")))
        action = "zero" if 2 + bonus.toughness <= 0 else "modify"
    expected_hand = ((obj.face,) if action == "return" else ()) + library[: int(row["draw"])]
    expected_grave = pending.graveyard + ((obj.face,) if action == "destroy" else ()) + (spell,)
    if action == "zero":
        # The spell goes to the graveyard before state-based actions are checked.
        expected_grave += (obj.face,)
    if (
        end.hand != expected_hand
        or end.library != library[int(row["draw"]) :]
        or end.graveyard != expected_grave
        or end.exile != ((obj.face,) if action == "exile" else ())
        or bool(end.board.objects) != (action == "modify")
        or (action == "modify" and end.board.objects["target"].temporary != bonus)
    ):
        raise ValueError(f"Unexpected resolution of {row['name']} against {kind}")
    return True


def check_targets(cards):
    counts = Counter()
    with Path(__file__).with_name("target_cases.csv").open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    checked = set()
    for row in rows:
        name = row["name"]
        if name in checked:
            raise ValueError(f"Duplicate fixture {name}")
        checked.add(name)
        for kind in TYPES:
            valid = run_case(cards[name], row, kind)
            counts["legal_target_groups" if valid else "rejected"] += 1
    if checked != {name for name, spell in cards.items() if spell.target}:
        raise ValueError("Update targeted development cases")
    return dict(cards=len(checked), **counts)

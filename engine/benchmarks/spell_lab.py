"""Offline Oracle replay for the isolated spell lab. No learned labels."""

import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path

from app.card_intel.mechanics import describe
from app.card_intel.scryfall_parser import normalize_scryfall_card
from app.card_intel.spells import compile_spell
from app.simulator.mechanics_lab import Board, Permanent
from app.simulator.spell_lab import State, cast, counter, resolve, use_permanent
from benchmarks.target_replay import check_targets


def replay(cards, gear, bear):
    library = tuple(
        cards[name]
        for name in (
            "Divination",
            "Harmonize",
            "Village Rites",
            "Big Score",
            "Concentrate",
            "Quick Study",
        )
    )
    # Start with Raise the Alarm and an unequipped permanent. Each step spends actual pool units.
    start = State(
        Board({"gear": Permanent(gear), "bear": bear}, pool="CWCCB"),
        (cards["Raise the Alarm"], cards["Deadly Dispute"]),
        library,
    )
    pending, _ = cast(start, 0)
    tokens, _ = resolve(pending)
    equip_index = next(i for i, a in enumerate(gear.abilities) if a.kind == "equip")
    equipped, _ = use_permanent(tokens, "gear", equip_index, target="bear", sorcery_window=True)
    paid, events = cast(equipped, 0, sacrifices=("bear",))
    if paid.board.pool or paid.hand or len(paid.stack) != 2:
        raise ValueError("Cost and trigger sequence failed")
    stopped = counter(paid, 0)
    denied, _ = resolve(stopped)
    if denied.hand != library[:2] or set(denied.board.objects) != {"gear", "token-1", "token-2"}:
        raise ValueError("Counter must preserve independent trigger only")
    drawn, trigger = resolve(paid)
    completed, effects = resolve(drawn)
    spent, mana = use_permanent(completed, "token-3", 0, color="B")
    final, _ = cast(spent, 2, sacrifices=("token-2",))
    if completed.hand != library[:4] or spent.board.pool != "B" or final.board.pool or final.lost:
        raise ValueError("Token, draw or mana sequence failed")
    finished, _ = resolve(final)
    if finished.library or finished.lost or finished.board.draws != 6:
        raise ValueError("Follow-up resolution failed")
    return dict(
        total_after_follow_up=finished.board.draws,
        cast_events=events,
        trigger=trigger,
        resolution=effects,
        treasure=mana,
        countered_draws=denied.board.draws,
        resolved_draws=completed.board.draws,
        follow_up_cast=final.stack[-1].face.name,
    )


def check_cases(cards, bear):
    """Fixed development examples. Missing cards must fail even if another card is added."""
    with Path(__file__).with_name("spell_cases.csv").open(encoding="utf-8") as file:
        cases = list(csv.DictReader(file))
    checked = set()
    for case in cases:
        name = case["name"]
        if name in checked or name not in cards:
            raise ValueError(f"Duplicate or missing case: {name}")
        spell = cards[name]
        objects = {str(i): bear for i in range(int(case["sacrifice"]))}
        discard = bool(int(case["discard"]))
        hand = (spell, bear.face) if discard else (spell,)
        library = (bear.face,) * 4
        initial = State(Board(objects, pool=case["pool"]), hand, library)
        pending, _ = cast(
            initial,
            0,
            sacrifices=tuple(objects),
            discard=1 if discard else None,
            sorcery_window=True,
        )
        if (
            pending.hand
            or pending.board.pool
            or pending.board.objects
            or len(pending.graveyard) != len(objects) + int(discard)
            or pending.stack != (spell,)
        ):
            raise ValueError(f"Unexpected cost: {name}")
        denied = counter(pending, 0)
        if (
            denied.hand
            or denied.library != library
            or denied.board != pending.board
            or denied.stack
        ):
            raise ValueError(f"Unexpected counter result: {name}")
        resolved, _ = resolve(pending)
        tokens = [obj.face.name for obj in resolved.board.objects.values()]
        draws = int(case["draws"])
        if (
            resolved.hand != library[:draws]
            or resolved.library != library[draws:]
            or tokens != [case["token"]] * int(case["count"])
            or resolved.stack
            or resolved.graveyard != denied.graveyard
            or resolved.graveyard[-1] != spell
        ):
            raise ValueError(f"Unexpected resolution: {name}")
        checked.add(name)
    return sorted(checked)


def audit(path):
    cards = {}
    gear = bear = None
    eligible = 0
    with gzip.open(path, "rt", encoding="utf-8") as rows:
        for line in rows:
            raw = json.loads(line)
            card = normalize_scryfall_card(raw)
            if not card or card["legalities"].get("commander") != "legal":
                continue
            if card["name"] == "Runeclaw Bear":
                bear = Permanent(describe(card)[0], int(raw["toughness"]))
            if card["name"] == "Skullclamp":
                gear = describe(card)[0]
            if card["type_line"] not in {"Instant", "Sorcery"} or card["card_faces"]:
                continue
            eligible += 1
            if spell := compile_spell(card):
                cards[card["name"]] = spell
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    return dict(
        sha256=digest,
        ordinary_single_face_records=eligible,
        compiled_names=sorted(cards),
        paired_checks=check_cases(cards, bear),
        targeted_checks=check_targets(cards),
        replay=replay(cards, gear, bear),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("oracle", type=Path)
    print(json.dumps(audit(parser.parse_args().oracle), indent=2, sort_keys=True))

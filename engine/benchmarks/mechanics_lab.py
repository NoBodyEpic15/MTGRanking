"""Structural coverage and real Oracle action probes. No score changes."""

import argparse
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path

from app.card_intel.mechanics import Mana, describe
from app.card_intel.scryfall_parser import normalize_scryfall_card
from app.simulator.mechanics_lab import Board, Permanent, activate, pay_printed_mana
from benchmarks.equipment_probe import scenarios

PROBES = {
    "Ancient Ziggurat",
    "Omen Hawker",
    "Skullclamp",
    "Ashnod's Altar",
    "Mind Stone",
    "Sol Ring",
    "Llanowar Elves",
    "Arcane Signet",
}


def exercise(cards):
    objects = {name: Permanent(describe(card)[0]) for name, card in cards.items()}
    creature = Permanent(describe(dict(name="Token", type_line="Creature — Soldier"))[0], 1)
    reference = scenarios(cards["Skullclamp"]["oracle_text"])
    traces = {}
    for key, toughness, mana, exile, outlet in (
        ("one_toughness", 1, "C", False, False),
        ("two_toughness", 2, "C", False, False),
        ("anthem", 2, "C", False, False),
        ("outlet_after_anthem", 2, "C", False, True),
        ("exile_replacement", 1, "C", True, False),
        ("no_mana", 1, "", False, False),
    ):
        board = Board(
            {
                "gear": objects["Skullclamp"],
                "body": Permanent(creature.face, toughness),
                "outlet": objects["Ashnod's Altar"],
            },
            pool=mana,
            exile_instead=exile,
        )
        try:
            after, events = activate(board, "gear", 2, target="body", sorcery_window=True)
        except ValueError as exc:
            if key != "no_mana" or str(exc) != "Insufficient generic mana":
                raise
            after, events = board, ("unaffordable",)
        if outlet:
            after, more = activate(after, "outlet", 0, sacrifice="body")
            events += more
        expected = reference[key]
        if (
            after.draws != expected["draws"]
            or [e for e in events if not e.startswith("add:")] != expected["events"]
            or after.pool != ("CC" if outlet else "")
        ):
            raise ValueError(f"Trace mismatch: {key}")
        traces[key] = dict(events=events, draws=after.draws, pool=after.pool)

    board = Board(
        {
            "ring": objects["Sol Ring"],
            "stone": objects["Mind Stone"],
            "elf": Permanent(objects["Llanowar Elves"].face, 1),
            "signet": objects["Arcane Signet"],
        },
        identity="GU",
    )
    for uid, index, color in [
        ("ring", 0, None),
        ("stone", 1, None),
        ("elf", 0, None),
        ("signet", 0, "U"),
    ]:
        board, events = activate(board, uid, index, color=color)
        traces[uid] = dict(events=events, draws=board.draws, pool=board.pool)
    if board.pool != "CGU" or board.draws != 1 or "stone" in board.objects:
        raise ValueError("Mana sequence mismatch")
    ziggurat, _ = activate(Board({"land": objects["Ancient Ziggurat"]}), "land", 0, color="G")
    elf_paid = pay_printed_mana(ziggurat, objects["Llanowar Elves"].face)
    hawker, _ = activate(
        Board({"body": Permanent(objects["Omen Hawker"].face, 1), "stone": objects["Mind Stone"]}),
        "body",
        0,
    )
    for start in [ziggurat, hawker]:
        try:
            pay_printed_mana(start, objects["Sol Ring"].face)
        except ValueError as exc:
            if str(exc) != "Insufficient generic mana":
                raise
        else:
            raise ValueError("Illegal Sol Ring payment")
    stone_paid, _ = activate(hawker, "stone", 1)
    if elf_paid.restricted or stone_paid.draws != 1 or len(stone_paid.restricted) != 1:
        raise ValueError("Restricted payment mismatch")
    traces["restricted"] = dict(
        elf_paid=True, stone_draws=stone_paid.draws, blocked_ring_payments=2
    )
    return traces


def audit(path):
    counts, cards = Counter(), {}
    with gzip.open(path, "rt", encoding="utf-8") as source:
        for line in source:
            card = normalize_scryfall_card(json.loads(line))
            if not card or card["legalities"].get("commander") != "legal":
                continue
            counts["legal_records"] += 1
            if card["name"] in PROBES:
                cards[card["name"]] = card
            for face in describe(card):
                counts["faces"] += 1
                counts["unparsed_lines"] += len(face.unknown)
                counts["parsed_lines"] += len(face.abilities)
                if face.abilities:
                    counts["partial" if face.unknown else "all_lines_matched"] += 1
                if any(isinstance(a.effect, Mana) for a in face.abilities):
                    counts["mana_faces"] += 1
                    if any(
                        isinstance(a.effect, Mana) and a.effect.spending for a in face.abilities
                    ):
                        counts["restricted_faces"] += 1
                        counts["restricted_without_unparsed_lines"] += int(not face.unknown)
                    counts["mana_faces_without_unparsed_lines"] += int(not face.unknown)
                    counts["mana_faces_without_blocking_text"] += int(not face.blocking_text)
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    return dict(sha256=digest, counts=counts, probes=exercise(cards))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("oracle", type=Path)
    print(json.dumps(audit(parser.parse_args().oracle), indent=2, sort_keys=True))

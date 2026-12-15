"""Run a balanced, descriptive four-seat stress test against public fixtures."""

import argparse
import gzip
import json
from pathlib import Path
from statistics import mean

from app.lenses import evaluate_deck_with_lenses
from app.simulator import from_resolved
from app.simulator.table import balanced
from benchmarks.precons import audited

DEFAULT = ("Arcane Maelstrom", "Quantum Quandrix", "Draconic Rage", "Party Time")


def run(oracle, decks, names, draws=32, rounds=16):
    if len(set(names)) != 4 or draws < 1:
        raise ValueError("Choose four distinct reference lists and at least one seed")
    profiles = {}
    for item, entries, _ in audited(oracle, decks):
        if entries and item["name"] in names:
            cmd, main = entries
            profiles[item["name"]] = from_resolved(cmd, main, evaluate_deck_with_lenses(cmd, main))
    if set(names) != profiles.keys():
        raise ValueError(f"Missing or rejected lists: {set(names) - profiles.keys()}")
    group = tuple(profiles[name] for name in names)
    needed = {c.name for deck in group for c in (*deck.commanders, *deck.library) if c.creature}
    power = {}
    with gzip.open(oracle, "rt", encoding="utf-8") as file:
        for line in file:
            item = json.loads(line)
            if item.get("name") not in needed or item["legalities"]["commander"] != "legal":
                continue
            face = (item.get("card_faces") or [item])[0]
            value = face.get("power", "")
            if value.isdigit():
                power[item["name"]] = int(value)
    results = list(balanced(group, power, range(100, 100 + draws), rounds))
    return dict(
        seeds=draws,
        rounds=rounds,
        games=len(results),
        unmapped_power=sorted(needed - power.keys()),
        unresolved=sum(r.winner is None for r in results),
        finishes={name: sum(r.winner == i for r in results) for i, name in enumerate(names)},
        mean_damage={
            name: round(mean(r.damage[i] for r in results), 3) for i, name in enumerate(names)
        },
        events={
            k: sum(getattr(r, k) for r in results)
            for k in ("wipes", "removals", "saves", "recasts")
        },
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("oracle", type=Path)
    cli.add_argument("decks", type=Path)
    cli.add_argument("--names", nargs=4, default=DEFAULT)
    cli.add_argument("--draws", type=int, default=32)
    cli.add_argument("--rounds", type=int, default=16)
    args = cli.parse_args()
    print(json.dumps(run(args.oracle, args.decks, args.names, args.draws, args.rounds), indent=2))

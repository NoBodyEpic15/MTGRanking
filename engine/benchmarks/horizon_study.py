"""Compare two land policies under identical effects, spell planner and shuffles."""

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

import numpy as np

from app.lenses import evaluate_deck_with_lenses
from app.simulator import from_resolved
from app.simulator.horizon import HorizonPilot
from app.simulator.triggers import deck_rules
from benchmarks.precons import audited


def play(deck, rules, key, lookahead):
    actor = HorizonPilot(deck, np.random.default_rng(key), rules, lookahead=lookahead)
    for t in range(1, 9):
        actor.turn(t)
        if actor.life <= 0:
            break
    return actor


def measure(item, entries, trials, seed):
    c, m = entries
    deck = from_resolved(c, m, evaluate_deck_with_lenses(c, m))
    rules = deck_rules([*c, *m], extended=True)
    listeners = sum(any(e.event != "resolve" for e in r.effects) for r in rules.values())
    counts = Counter()
    for trial in range(trials):
        key = [seed, trial]
        for enabled, tag in ((False, "base"), (True, "plan")):
            actor = play(deck, rules, key, enabled)
            early = 0 < actor.first <= 4
            counts[tag + "_t4"] += early
            counts[tag + "_t8"] += bool(actor.first)
            counts[tag + "_hit"] += any(len(set(e.path)) >= 2 for e in actor.fired)
            counts[tag + "_chain"] += any(len(set(e.path)) >= 3 for e in actor.fired)
            counts[tag + "_landfall"] += any(e.effect.event == "landfall" for e in actor.fired)
            if not enabled:
                previous = early
            else:
                counts["changed_land"] += actor.changed_lands > 0
                counts["gained_t4"] += early and not previous
                counts["lost_t4"] += previous and not early
    return dict(
        code=item["set_code"], name=item["name"], listeners=listeners, trials=trials, **counts
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("oracle", type=Path)
    parser.add_argument("decks", type=Path)
    parser.add_argument("--trials", type=int, default=128)
    parser.add_argument("--seed", type=int, default=61703)
    args = parser.parse_args()
    if args.trials < 1 or args.seed < 0:
        parser.error("Use positive trials and a nonnegative seed")
    writer = None
    for item, entries, _ in audited(args.oracle, args.decks):
        if not entries:
            continue
        row = measure(item, entries, args.trials, args.seed)
        if writer is None:
            writer = csv.DictWriter(sys.stdout, fieldnames=list(row), lineterminator="\n")
            writer.writeheader()
        writer.writerow(row)
    if writer is None:
        parser.error("No accepted decks")

"""Paired sequencing study. Only event-enabled decks enter the paired trials."""

import argparse
import csv
import json
import sys
from collections import Counter
from dataclasses import asdict
from pathlib import Path

import numpy as np

from app.lenses import evaluate_deck_with_lenses
from app.simulator import from_resolved
from app.simulator.triggers import TriggerPilot, deck_rules
from benchmarks.precons import audited


def replay(deck, rules, seed, plan, wipe):
    pilot = TriggerPilot(deck, np.random.default_rng(seed), rules, plan=plan)
    for t in range(1, 9):
        pilot.turn(t)
        if t == wipe:
            pilot.disrupt(wipe=True)
        if pilot.life <= 0:
            break
    return pilot


def observe(deck, rules, seed, plan, wipe):
    pilot = replay(deck, rules, seed, plan, wipe)
    return (
        any(len(set(e.path)) >= 2 for e in pilot.fired),
        any(e.turn > 5 and len(set(e.path)) >= 2 for e in pilot.fired),
        any(len(set(e.path)) >= 3 for e in pilot.fired),
        bool(pilot.first and pilot.first <= 4),
        pilot.reorders,
    )


def study(cases, trials, seed, wipe):
    for item, entries, _ in cases:
        if not entries:
            continue
        c, m = entries
        rules = deck_rules([*c, *m])
        listeners = sum(any(e.event != "resolve" for e in r.effects) for r in rules.values())
        if not listeners:
            continue
        deck = from_resolved(c, m, evaluate_deck_with_lenses(c, m))
        counts = Counter()
        for trial in range(trials):
            # Both policies receive identical initial randomness and no future information.
            key = [seed, trial]
            for plan in (False, True):
                hit, late, chain, early, swaps = observe(deck, rules, key, plan, wipe)
                tag = "plan" if plan else "greedy"
                counts[tag + "_hit"] += hit
                counts[tag + "_late"] += late
                counts[tag + "_chain"] += chain
                counts[tag + "_t4"] += early
                if not plan:
                    baseline = hit
                else:
                    counts["reordered"] += swaps > 0
                    counts["gained_first"] += hit and not baseline
                    counts["lost_first"] += baseline and not hit
        yield dict(
            code=item["set_code"],
            name=item["name"],
            listeners=listeners,
            trials=trials,
            wipe=wipe,
            **counts,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("oracle", type=Path)
    parser.add_argument("decks", type=Path)
    parser.add_argument("--trials", type=int, default=512)
    parser.add_argument("--seed", type=int, default=61703)
    parser.add_argument("--replay", metavar="DECK_NAME", help="Print both traces as JSON")
    parser.add_argument("--trial", type=int, default=0)
    parser.add_argument("--wipe", type=int, choices=[0, 5], default=0)
    args = parser.parse_args()
    if args.trials < 1 or args.seed < 0:
        parser.error("Use positive trials and a nonnegative seed")
    cases = list(audited(args.oracle, args.decks))
    if args.replay is not None:
        matches = [e for item, e, _ in cases if e and item["name"] == args.replay]
        if len(matches) != 1 or args.trial < 0:
            parser.error("Use a unique accepted deck name and a nonnegative trial")
        c, m = matches[0]
        deck = from_resolved(c, m, evaluate_deck_with_lenses(c, m))
        rules = deck_rules([*c, *m])
        traces = {}
        for plan in (False, True):
            pilot = replay(deck, rules, [args.seed, args.trial], plan, args.wipe)
            traces["plan" if plan else "greedy"] = {
                "reorders": pilot.reorders,
                "plays": pilot.plays,
                "effects": [asdict(e) for e in pilot.fired],
            }
        print(json.dumps(traces, indent=2))
        sys.exit(0)
    records = [row for wipe in (0, 5) for row in study(cases, args.trials, args.seed, wipe)]
    if not records:
        parser.error("No accepted decks with supported listeners")
    writer = csv.DictWriter(sys.stdout, fieldnames=list(records[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(records)

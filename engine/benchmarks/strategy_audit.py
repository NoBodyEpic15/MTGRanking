"""Measure coverage and commander specificity with all eligible same-color controls."""

import argparse
import csv
import sys
from pathlib import Path

from app.card_intel.strategy import graph, inspect_deck
from benchmarks.precons import audited


def rows(cases):
    pool = []
    for item, entries, _ in cases:
        if entries is None:
            continue
        commanders, mainboard = entries
        result = inspect_deck(commanders, mainboard)
        colors = frozenset(color for card in commanders for color in card.color_identity)
        leaders = [p for p in result.profiles if p.commander]
        main = [p for p in result.profiles if not p.commander]
        pool.append((item, colors, leaders, main, result))

    for item, colors, leaders, _, result in pool:
        names = {p.name for p in leaders}
        strengths = []
        for _, other_colors, other_leaders, other_main, _ in pool:
            if colors != other_colors or names.intersection(
                p.name for p in other_leaders + other_main
            ):
                continue
            control = graph(leaders + other_main, limit=0)
            strengths.append(max((len(s.direct_support) for s in control.strategies), default=0))
        anchored = [s for s in result.strategies if s.commanders]
        actual = len(anchored[0].direct_support) if anchored else 0
        yield {
            "code": item["set_code"],
            "name": item["name"],
            "colors": "".join(sorted(colors)),
            "commander_themes": "|".join(s.archetype for s in anchored),
            "other_themes": "|".join(s.archetype for s in result.strategies if not s.commanders),
            "strongest_direct": actual,
            "controls": len(strengths),
            "control_hits": sum(x > 0 for x in strengths),
            "wins": sum(actual > x for x in strengths),
            "ties": strengths.count(actual),
            "losses": sum(actual < x for x in strengths),
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("oracle", type=Path)
    parser.add_argument("decks", type=Path)
    args = parser.parse_args()
    records = list(rows(audited(args.oracle, args.decks)))
    if not records:
        parser.error("No accepted decks")
    writer = csv.DictWriter(sys.stdout, fieldnames=list(records[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(records)

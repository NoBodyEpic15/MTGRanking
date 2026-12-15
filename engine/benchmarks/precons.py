"""Offline cross-deck audit. Supply a local Oracle JSONL gzip and taw decks_v2.json."""

import argparse
import csv
import gzip
import json
from pathlib import Path

from app.analyzer import analyze_deck
from app.card_intel.scryfall_parser import normalize_card_name as key
from app.card_intel.scryfall_parser import normalize_scryfall_card
from app.importers.models import ResolvedDeckCard
from app.importers.validator import validate_commander_deck
from app.lenses import evaluate_deck_with_lenses
from app.simulator import Config, GoldfishSimulator, from_resolved
from app.simulator.sequencing import SequencedSimulator


def reference_lists(path):
    seen = set()
    for item in json.loads(path.read_text(encoding="utf-8")):
        if (
            item["type"] != "Commander Deck"
            or not "2020-04-17" <= item["release_date"] <= "2026-11-13"
        ):
            continue
        signature = tuple(
            sorted(
                (zone, key(c["name"]).removesuffix(" (prepared)"), c["count"])
                for zone in ("commander", "cards")
                for c in item[zone]
            )
        )
        if signature in seen:
            continue
        seen.add(signature)
        yield item


def catalog(path, lists):
    wanted = {
        key(c["name"]).removesuffix(" (prepared)")
        for d in lists
        for z in ("commander", "cards")
        for c in d[z]
    }
    records = {}
    with gzip.open(path, "rt", encoding="utf-8") as file:
        for line in file:
            item = json.loads(line)
            if item.get("layout") in {
                "token",
                "double_faced_token",
                "emblem",
                "art_series",
                "front_card",
            }:
                continue
            name = key(item.get("name", ""))
            front = name.split(" // ")[0]
            if name in wanted or front in wanted:
                row = normalize_scryfall_card(item)
                if row:
                    if name not in records or row["legalities"].get("commander") == "legal":
                        records[name] = row
                    records.setdefault(front, row)
    return records


def resolve(item, records):
    def group(zone):
        return [
            ResolvedDeckCard(
                **records[key(c["name"]).removesuffix(" (prepared)")],
                input_name=c["name"],
                quantity=c["count"],
                section="mainboard" if zone == "cards" else "commander",
                match_method="exact_name",
                resolved=True,
            )
            for c in item[zone]
        ]

    return group("commander"), group("cards")


def audited(oracle, decks):
    lists = list(reference_lists(decks))
    records = catalog(oracle, lists)
    for item in lists:
        try:
            commanders, main = resolve(item, records)
        except KeyError as exc:
            yield item, None, f"unresolved {exc}"
            continue
        result = validate_commander_deck(commanders, main)
        if not result.is_legal:
            yield item, None, ", ".join(e.code for e in result.errors)
            continue
        yield item, (commanders, main), ""


def audit(oracle, decks, config, trials=256):
    for item, entries, error in audited(oracle, decks):
        row = dict(
            code=item["set_code"],
            name=item["name"],
            date=item["release_date"],
            status=error or "ok",
        )
        if entries:
            c, m = entries
            report = analyze_deck(c, m)
            deck = from_resolved(c, m, evaluate_deck_with_lenses(c, m))
            result = GoldfishSimulator().simulate(deck, config)
            detail = SequencedSimulator().simulate(deck, Config(trials, config.seed, config.turns))
            row.update(
                sequenced_t4=detail.commander_curve.by(4),
                sequenced_end=detail.commander_cast_rate,
                unknown_sources=sum(1 for x in deck.library if x.land and not x.source),
                unsupported_costs=sum(1 for x in deck.library if not x.mana_supported),
                power=report.power_rating,
                building=report.deckbuilding_score,
                lands=report.total_lands,
                keep=result.keepable_hand_rate,
                screw=result.mana_screw_rate,
                commander_t4=result.commander_curve.by(4),
                commander_end=result.commander_cast_rate,
                payoff_end=result.lens_payoff_rate if any(x.payoff for x in deck.library) else None,
            )
        yield row


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("oracle", type=Path)
    parser.add_argument("decks", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--iterations", type=int, default=2000)
    parser.add_argument("--trials", type=int, default=256)
    args = parser.parse_args()
    rows = list(audit(args.oracle, args.decks, Config(args.iterations, 61703), args.trials))
    with args.output.open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
        writer.writeheader()
        writer.writerows(rows)
    print(sum(r["status"] == "ok" for r in rows), "accepted of", len(rows))

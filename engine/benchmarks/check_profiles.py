"""Check an offline snapshot against uncached extraction on every input record."""

import argparse
import gzip
import json
from pathlib import Path
from statistics import median
from time import perf_counter

from app.api.samples import get_sample_card_records
from app.card_intel.knowledge import canonical, fingerprint, load_snapshot, lookup
from app.card_intel.scryfall_parser import normalize_scryfall_card
from app.card_intel.signals import Profile, extract_profile


def verify(oracle: Path, snapshot: Path) -> int:
    cached = load_snapshot(str(snapshot))
    if not cached:
        raise ValueError("Empty or incompatible profile snapshot")
    checked = 0
    with gzip.open(oracle, "rt", encoding="utf-8") as source:
        for line in source:
            card = normalize_scryfall_card(json.loads(line))
            if card is None:
                continue
            key = fingerprint(canonical(card))
            if key not in cached or Profile.model_validate_json(cached[key]) != extract_profile(
                card
            ):
                raise ValueError(f"Profile mismatch for {card['name']}")
            checked += 1
    if not checked:
        raise ValueError("No usable Oracle input")
    return checked


def timing(snapshot: Path) -> None:
    cards = [c.model_dump() for c in get_sample_card_records()]
    path = str(snapshot)
    matches = sum(fingerprint(canonical(c)) in load_snapshot(path) for c in cards)
    print(f"Sample catalog snapshot hits {matches}/{len(cards)}")
    for mode in ("fresh", "snapshot", "warm"):
        lookup.cache_clear()
        elapsed = []
        for iteration in range(8):
            if mode == "snapshot":
                lookup.cache_clear()
            start = perf_counter()
            for card in cards:
                if mode == "fresh":
                    extract_profile(card)
                else:
                    Profile.model_validate_json(lookup(canonical(card), path))
            if iteration:
                elapsed.append(perf_counter() - start)
        print(mode, round(1000 * median(elapsed), 2), "ms")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("oracle", type=Path)
    parser.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    print(verify(args.oracle, args.snapshot), "records verified")
    timing(args.snapshot)

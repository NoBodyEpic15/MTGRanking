"""Measure profile coverage and audit direct mana against a local Oracle JSONL gzip."""

import argparse
import gzip
import json
from collections import Counter
from pathlib import Path

from app.card_intel.scryfall_parser import normalize_scryfall_card
from app.card_intel.signals import profile


def audit(path: Path) -> dict:
    counts = Counter()
    discrepancies = []
    with gzip.open(path, "rt", encoding="utf-8") as source:
        for line in source:
            raw = json.loads(line)
            card = normalize_scryfall_card(raw)
            if card is None:
                counts["skipped"] += 1
                continue
            result = profile(card)
            counts["cards"] += 1
            counts["conditions"] += bool(result.conditions)
            counts["activation_speed"] += bool(result.activation_speed)
            counts["back_face_signals"] += bool(result.back_face_signals)
            counts["summoning_sick_relevant"] += result.summoning_sick_relevant is not None
            counts["colors_produced"] += bool(result.colors_produced)
            listed = set(raw.get("produced_mana") or [])
            direct = set(result.colors_produced)
            counts["listed_mana"] += bool(listed)
            counts["listed_but_not_detected"] += bool(listed - direct)
            if direct - listed:
                discrepancies.append({"name": result.name, "extra_types": sorted(direct - listed)})
    return {"counts": dict(counts), "additional_mana": discrepancies}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("oracle", type=Path)
    print(json.dumps(audit(parser.parse_args().oracle), indent=2))

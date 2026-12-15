"""Build an optional atomic, local-only printed-card snapshot from Oracle JSONL gzip."""

import argparse
import gzip
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from app.card_intel.knowledge import FORMAT, canonical, fingerprint, revision
from app.card_intel.scryfall_parser import normalize_scryfall_card
from app.card_intel.signals import extract_profile


def build(oracle: Path, destination: Path) -> int:
    if destination.resolve() == oracle.resolve():
        raise ValueError("Choose a separate snapshot path")
    seen = set()
    with NamedTemporaryFile(dir=destination.parent, delete=False) as temp:
        path = Path(temp.name)
    try:
        with (
            gzip.open(oracle, "rt", encoding="utf-8") as source,
            gzip.open(path, "wt", encoding="utf-8", compresslevel=6) as output,
        ):
            print(json.dumps({"format": FORMAT, "revision": revision()}), file=output)
            for line in source:
                card = normalize_scryfall_card(json.loads(line))
                if not card:
                    continue
                key = canonical(card)
                digest = fingerprint(key)
                if digest in seen:
                    continue
                seen.add(digest)
                result = extract_profile(json.loads(key)).model_dump_json()
                print(json.dumps([digest, result], ensure_ascii=False), file=output)
        if not seen:
            raise ValueError("No usable cards in snapshot")
        os.replace(path, destination)
        return len(seen)
    finally:
        path.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("oracle", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    print(build(args.oracle, args.destination), "distinct profiles")

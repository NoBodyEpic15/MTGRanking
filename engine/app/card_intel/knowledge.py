"""Content-addressed printed mechanics. No user decks or game state in the cache."""

import gzip
import hashlib
import json
import logging
from collections.abc import Mapping
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.config import get_settings

# Bump for incompatible file format changes. Rule edits invalidate the file automatically.
FORMAT = 1
RULES = (
    "signals.py", "requirements.py", "attributes.py", "knowledge.py", "sacrifice.py", "discard.py"
)
FIELDS = ("name", "layout", "type_line", "oracle_text", "mana_cost", "cmc", "colors", "keywords")


@lru_cache(maxsize=1)
def revision() -> str:
    digest = hashlib.sha256()
    for filename in RULES:
        digest.update(Path(__file__).with_name(filename).read_bytes())
    return digest.hexdigest()


def canonical(card: Mapping[str, Any]) -> str:
    """Whitelist the fields read by the extractor, including each face in printed order."""
    payload = {key: card.get(key) for key in FIELDS}
    payload["name"] = payload["name"] or card.get("input_name") or ""
    payload["cmc"] = float(payload["cmc"] or 0)
    payload["card_faces"] = [
        {key: face.get(key) for key in FIELDS} if isinstance(face, Mapping) else None
        for face in card.get("card_faces") or []
    ]
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def fingerprint(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


@lru_cache(maxsize=1)
def load_snapshot(path: str) -> dict[str, str]:
    if not path:
        return {}
    try:
        with gzip.open(path, "rt", encoding="utf-8") as source:
            header = json.loads(next(source))
            if header != {"format": FORMAT, "revision": revision()}:
                raise ValueError("incompatible extractor or format")
            records = {}
            for line in source:
                digest, value = json.loads(line)
                if not isinstance(digest, str) or not isinstance(value, str):
                    raise ValueError("invalid profile record")
                records[digest] = value
            return records
    except (OSError, EOFError, ValueError, TypeError, StopIteration) as error:
        logging.getLogger(__name__).warning("Ignoring profile snapshot (%s)", error)
        return {}


@lru_cache(maxsize=4096)
def lookup(key: str, path: str) -> str:
    from app.card_intel.signals import Profile, extract_profile

    if path:
        stored = load_snapshot(path).get(fingerprint(key))
        if stored:
            try:
                Profile.model_validate_json(stored)
                return stored
            except ValueError:
                pass
    return extract_profile(json.loads(key)).model_dump_json()


def serialized_profile(data: Mapping[str, Any]) -> str:
    return lookup(canonical(data), get_settings().profile_snapshot_path)

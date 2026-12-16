"""Offline diagnostic census. Mention, strategy evidence and compiled events are distinct."""

import argparse
import gzip
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from app.card_intel.scryfall_parser import normalize_scryfall_card
from app.card_intel.signals import extract_profile
from app.simulator.triggers import compile_rules
from benchmarks.equipment_probe import scenarios

# Independent search cues, not labels. Restrict matches to the same evidence line.
CUES = {
    "draw": (r"\bdraws?\b", "draw", {"draw"}),
    "life_gain": (r"\bgains? [^.;]{1,30} life\b", "life_gain", {"life"}),
    "creature_token": (r"\bcreature tokens?\b", "creature_token", {"tokens", "artifact_tokens"}),
    "counter": (r"\+1/\+1 counters?\b", "counter", set()),
    "sacrifice_creature": (r"\bsacrifices? [^.;]{0,40}\bcreatures?\b", "sacrifice_creature", set()),
    "graveyard_return": (r"\breturn\b[^.;]*from your graveyard", "graveyard_return", set()),
}
PATTERNS = {k: re.compile(v[0], re.I) for k, v in CUES.items()}
# A targeted challenge set. Evaluate the printed ability to supply the named resource.
CASES = {
    "draw": (
        ["Skullclamp", "Divination", "Harmonize", "Concentrate", "Inspiration", "Brainstorm"],
        ["Underworld Dreams", "Narset, Parter of Veils", "Spirit of the Labyrinth"],
    ),
    "creature_token": (
        ["Raise the Alarm", "Dragon Fodder", "Krenko, Mob Boss", "Sram's Expertise"],
        ["Anointed Procession", "Parallel Lives", "Smothering Tithe", "Academy Manufactor"],
    ),
    "sacrifice_creature": (
        ["Viscera Seer", "Ashnod's Altar", "Village Rites", "Deadly Dispute"],
        ["Blood Artist", "Zulaport Cutthroat", "Dictate of Erebos", "Grave Pact"],
    ),
    "counter": (
        ["Travel Preparations", "Snakeskin Veil", "Oran-Rief, the Vastwood"],
        ["Hardened Scales", "Branching Evolution", "Inspiring Call"],
    ),
}


def observe(row):
    profile = extract_profile(row)
    text = row["oracle_text"].split("//")[0].strip()
    rules = compile_rules(row["name"], row["type_line"], row["oracle_text"], extended=True)
    signals = [s for s in profile.signals if s.origin == "text"]
    flags = {
        "records": True,
        "front_text": bool(text),
        "front_text_signal": bool(signals),
        "compiled_effect": bool(rules.effects),
        "back_signal": bool(profile.back_face_signals),
        "multiple_faces": len(row.get("card_faces") or []) > 1,
    }
    hits = {}
    for cue, pattern in PATTERNS.items():
        lines = {line.strip() for line in text.splitlines() if pattern.search(line)}
        if not lines:
            continue
        _, channel, outcomes = CUES[cue]
        hits[cue] = {
            "mention": True,
            "provider": any(
                s.direction == "provides" and s.channel == channel and s.evidence.strip() in lines
                for s in signals
            ),
            "compiled": any(
                e.outcome in outcomes and e.evidence.strip() in lines for e in rules.effects
            ),
        }
    possible = {s.channel for s in profile.signals if s.direction == "provides"}
    # The original developer labels include symmetric actions. Preserve that question
    # independently of the stricter graph projection.
    for choice in profile.sacrifice_choices:
        if choice.controller_can_participate:
            possible.update("sacrifice_" + kind for kind in choice.kinds)
    return flags, hits, possible


def audit(path, sample_size=10):
    totals = defaultdict(Counter)
    cues = defaultdict(Counter)
    review = defaultdict(list)
    cases = {
        (name, cue): expected
        for cue, groups in CASES.items()
        for expected, names in zip((True, False), groups, strict=True)
        for name in names
    }
    labels = json.loads(Path(__file__).with_name("mechanics_labels.json").read_text("utf-8"))
    observed = {}
    checks = []
    example = None
    with gzip.open(path, "rt", encoding="utf-8") as source:
        for line in source:
            totals["input"]["rows"] += 1
            raw = json.loads(line)
            row = normalize_scryfall_card(raw)
            if row is None:
                totals["input"]["skipped"] += 1
                continue
            flags, hits, channels = observe(row)
            totals["all"].update(flags)
            if row["legalities"].get("commander") != "legal":
                continue
            totals["legal"].update(flags)
            rank = row.get("edhrec_rank")
            popular = rank is not None and 1 <= rank <= 1000
            if popular:
                totals["rank_1_1000"].update(flags)
            if row["name"] == "Skullclamp":
                example = dict(
                    provider="draw" in channels,
                    compiled=flags["compiled_effect"],
                    reference=scenarios(row["oracle_text"]),
                )
            for cue, ratings in labels.items():
                if row["name"] in ratings:
                    observed[cue, row["name"]] = cue in channels
            for cue in CASES:
                key = row["name"], cue
                if key in cases:
                    checks.append(
                        dict(
                            name=key[0], cue=cue, expected=cases.pop(key), observed=cue in channels
                        )
                    )
            for cue, result in hits.items():
                cues[cue].update(result)
                # A keyword or earlier line can supply the role independently of this cue.
                cues[cue]["card_provider"] += int(CUES[cue][1] in channels)
                if popular:
                    cues[cue]["rank_1_1000_mentions"] += 1
                # Stable sample independent of signals, file order and runtime hash seed.
                digest = hashlib.sha256(f"v1:{cue}:{row['oracle_id']}".encode()).hexdigest()
                review[cue].append((digest, row["name"]))
    if cases or not totals["legal"]:
        raise ValueError(f"Incomplete input. Missing challenge cards: {sorted(cases)}")
    reviewed = []
    for cue, ratings in labels.items():
        for name, expected in ratings.items():
            if (cue, name) in observed:
                reviewed.append(
                    dict(name=name, cue=cue, expected=expected, observed=observed[cue, name])
                )
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    return dict(
        sha256=digest,
        totals=totals,
        equipment_example=example,
        reviewed=reviewed,
        missing_review_labels=sum(map(len, labels.values())) - len(reviewed),
        legal_front_cues=cues,
        challenges=sorted(checks, key=lambda x: (x["cue"], x["name"])),
        review={k: [n for _, n in sorted(v)[:sample_size]] for k, v in review.items()},
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("oracle", type=Path)
    print(json.dumps(audit(parser.parse_args().oracle), indent=2, sort_keys=True))

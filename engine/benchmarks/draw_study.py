"""Reproducible development comparison and prediction-free reviewer export."""

import argparse
import csv
import gzip
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from app.card_intel.scryfall_parser import normalize_scryfall_card
from benchmarks.draw_methods import DrawNB, classify, clean

ROOT = Path(__file__).parent
METHODS = ("baseline", "grammar", "ml", "hybrid")


def fingerprint(text):
    return " ".join(
        re.sub(r"\b(?:one|two|three|four|five|six|seven|x|\d+)\b", "#", clean(text)).split()
    )


def prepare(path):
    report = json.loads((ROOT / "mechanics_audit.json").read_text(encoding="utf-8"))
    labels = json.loads((ROOT / "draw_development.json").read_text(encoding="utf-8"))
    excluded = {
        c["name"] for key in ("challenges", "reviewed") for c in report[key]
    } | labels.keys()
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != report["sha256"]:
            raise ValueError("Use the Oracle snapshot pinned by mechanics_audit.json")
    development, blocked, candidates = {}, set(), []
    with gzip.open(path, "rt", encoding="utf-8") as rows:
        for raw in rows:
            card = normalize_scryfall_card(json.loads(raw))
            if not card or card["legalities"].get("commander") != "legal":
                continue
            name = card["name"]
            text = card["oracle_text"].split("//")[0].strip()
            group = fingerprint(text)
            if name in excluded:
                blocked.add(group)
                if name in labels:
                    development[name] = (card, text, labels[name])
            elif re.search(r"\bdraws?\b", text, re.I):
                uid = card["oracle_id"]
                rank = hashlib.sha256(f"draw-v1:{uid}".encode()).hexdigest()
                candidates.append((rank, uid, card, text, group))
    if development.keys() != labels.keys():
        raise ValueError("Missing development cases")
    blind = {}
    for _, uid, card, text, group in sorted(candidates, key=lambda x: x[0]):
        if group not in blocked and uid not in blind:
            blind[uid] = (card, text)
            blocked.add(group)
            if len(blind) == 100:
                return development, blind
    raise ValueError("Insufficient independent text groups")


def summarize(results):
    metrics = {}
    for key in METHODS:
        counts = Counter()
        for truth, preds in results:
            value = preds[key]
            if value is None:
                counts["unknown_positive" if truth else "unknown_negative"] += 1
            else:
                counts[("t" if value == truth else "f") + ("p" if value else "n")] += 1
        tp, fp, tn, fn = (counts[k] for k in ("tp", "fp", "tn", "fn"))
        positives = tp + fn + counts["unknown_positive"]
        metrics[key] = dict(
            tp=tp,
            fp=fp,
            tn=tn,
            fn=fn,
            unknown_positive=counts["unknown_positive"],
            unknown_negative=counts["unknown_negative"],
            precision=round(tp / (tp + fp), 4) if tp + fp else None,
            recall=round(tp / positives, 4) if positives else None,
            correct=tp + tn,
            total=len(results),
        )
    return metrics


def train(dev, exclude=None):
    return DrawNB((text, label) for _, text, label in dev.values() if fingerprint(text) != exclude)


def compare(dev):
    rows = []
    errors = {}
    for name, (card, text, label) in dev.items():
        preds = classify(card, text, train(dev, fingerprint(text)))
        rows.append((label, preds))
        if any(p != label for p in preds.values()):
            errors[name] = dict(expected=label, **preds)
    return dict(metrics=summarize(rows), disagreements=errors)


def export(blind):
    return [
        dict(id=uid, name=card["name"], front=text, label=None, notes="")
        for uid, (card, text) in blind.items()
    ]


def read_answers(path, blind):
    if path.suffix.lower() != ".csv":
        return json.loads(path.read_text(encoding="utf-8"))
    rows = []
    with path.open(encoding="utf-8-sig", newline="") as source:
        for record in csv.DictReader(source):
            uid = record["id"]
            if uid not in blind:
                raise ValueError("Unexpected Oracle ID")
            text = blind[uid][1]
            if hashlib.sha256(text.encode()).hexdigest() != record["front_sha256"]:
                raise ValueError("Front text mismatch")
            label = record["label"].strip().lower()
            rows.append(
                dict(
                    id=uid,
                    name=record["name"],
                    front=text,
                    label={"true": True, "false": False}.get(label),
                )
            )
    return rows


def score(dev, blind, answers):
    if len(answers) != len(blind) or {a["id"] for a in answers} != blind.keys():
        raise ValueError("Require one answer per exported ID")
    model = train(dev)
    rows = []
    for a in answers:
        card, text = blind[a["id"]]
        if a["front"] != text or a["name"] != card["name"] or type(a["label"]) is not bool:
            raise ValueError("Resolve all labels and preserve the original cards")
        rows.append((a["label"], classify(card, text, model)))
    return summarize(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("oracle", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--blind", action="store_true")
    mode.add_argument("--score", type=Path)
    args = parser.parse_args()
    dev, blind = prepare(args.oracle)
    if args.blind:
        result = export(blind)
    elif args.score:
        result = score(dev, blind, read_answers(args.score, blind))
    else:
        result = compare(dev)
    print(json.dumps(result, indent=2, sort_keys=True))

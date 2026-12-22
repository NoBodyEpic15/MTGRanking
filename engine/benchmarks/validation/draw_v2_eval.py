"""Offline evaluator and integrity checker for Stratified Draw Evaluation Benchmark v2."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from app.card_intel.scryfall_parser import normalize_scryfall_card
from benchmarks.draw_methods import DrawNB, baseline, classify, grammar
from benchmarks.draw_study import ROOT, fingerprint, train

STRATA_POSITIVE: tuple[str, ...] = (
    "pos_direct_unconditional",
    "pos_modal_and_saga",
    "pos_multi_clause_conditional",
    "pos_symmetric_and_targeted",
    "pos_keyword_draw",
    "pos_costed_activated_or_alt_draw",
)

STRATA_NEGATIVE: tuple[str, ...] = (
    "neg_opponent_only_draw",
    "neg_draw_punish_and_reaction",
    "neg_draw_restriction_and_replacement",
    "neg_generated_token_draw",
    "neg_hand_put_impulse_or_backface",
    "neg_draw_step_or_non_draw_text",
)

ALL_STRATA: tuple[str, ...] = STRATA_POSITIVE + STRATA_NEGATIVE

DEFAULT_DEV_PATH = Path(__file__).with_name("draw_v2_dev.json")
DEFAULT_MANIFEST_PATH = Path(__file__).with_name("draw_v2_blind_manifest.csv")


def front_text(card: dict[str, Any]) -> str:
    """Extract normalized front-face Oracle text matching draw_study.py."""
    return (card.get("oracle_text") or "").split("//")[0].strip()


def front_sha256(text: str) -> str:
    """Compute hex SHA-256 digest of front-face Oracle text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_draw_v2_dev(path: Path = DEFAULT_DEV_PATH) -> list[dict[str, Any]]:
    """Load the public N=60 Stratified Draw v2 development diagnostic corpus."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict):
        return list(payload["cases"])
    return list(payload)


def load_blind_manifest(path: Path = DEFAULT_MANIFEST_PATH) -> list[dict[str, str]]:
    """Load the blank N=60 Stratified Draw v2 blind review manifest."""
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _ratio(numerator: int, denominator: int) -> float | None:
    if denominator <= 0:
        return None
    return round(numerator / denominator, 4)


def summarize_method(rows: list[tuple[bool, bool | None]]) -> dict[str, Any]:
    """Compute classification metrics preserving explicit abstentions."""
    counts: Counter[str] = Counter()
    for truth, pred in rows:
        if pred is None:
            counts["unknown_positive" if truth else "unknown_negative"] += 1
        else:
            key = ("t" if pred == truth else "f") + ("p" if pred else "n")
            counts[key] += 1

    tp = counts["tp"]
    fp = counts["fp"]
    tn = counts["tn"]
    fn = counts["fn"]
    unknown_positive = counts["unknown_positive"]
    unknown_negative = counts["unknown_negative"]
    abstentions = unknown_positive + unknown_negative

    positives = tp + fn + unknown_positive
    negatives = tn + fp + unknown_negative
    total = positives + negatives
    attempted = tp + fp + tn + fn
    correct = tp + tn

    recall = _ratio(tp, positives)
    specificity = _ratio(tn, negatives)
    precision = _ratio(tp, tp + fp)

    balanced_accuracy: float | None
    if recall is not None and specificity is not None:
        balanced_accuracy = round((recall + specificity) / 2, 4)
    else:
        balanced_accuracy = None

    f1: float | None
    if precision is not None and recall is not None and (precision + recall) > 0:
        f1 = round(2 * precision * recall / (precision + recall), 4)
    else:
        f1 = None

    return {
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "unknown_positive": unknown_positive,
        "unknown_negative": unknown_negative,
        "abstentions": abstentions,
        "total": total,
        "positives": positives,
        "negatives": negatives,
        "attempted": attempted,
        "correct": correct,
        "overall_accuracy": _ratio(correct, total),
        "attempted_accuracy": _ratio(correct, attempted),
        "coverage": _ratio(attempted, total),
        "precision": precision,
        "recall": recall,
        "specificity": specificity,
        "balanced_accuracy": balanced_accuracy,
        "f1": f1,
    }


def check_disjointness(
    dev_cases: list[dict[str, Any]],
    manifest_rows: list[dict[str, str]],
    benchmarks_root: Path = ROOT,
) -> list[str]:
    """Validate internal uniqueness, blank manifest fields, and zero overlap vs v1/audit."""
    issues: list[str] = []

    dev_case_ids: set[str] = set()
    dev_oracle_ids: set[str] = set()
    dev_names: set[str] = set()
    dev_fps: set[str] = set()
    dev_shas: set[str] = set()

    for case in dev_cases:
        cid = case["id"]
        oid = case["oracle_id"]
        name_l = case["name"].lower()
        ft = front_text(case["card"])
        fp = fingerprint(ft)
        sha = case["front_sha256"]

        if cid in dev_case_ids:
            issues.append(f"Duplicate dev case id: {cid}")
        if oid in dev_oracle_ids:
            issues.append(f"Duplicate dev oracle_id: {oid} ({case['name']})")
        if name_l in dev_names:
            issues.append(f"Duplicate dev name: {case['name']}")
        if fp in dev_fps:
            issues.append(f"Duplicate dev fingerprint: {case['name']}")
        if sha in dev_shas:
            issues.append(f"Duplicate dev front_sha256: {case['name']}")

        dev_case_ids.add(cid)
        dev_oracle_ids.add(oid)
        dev_names.add(name_l)
        dev_fps.add(fp)
        dev_shas.add(sha)

    blind_oracle_ids: set[str] = set()
    blind_names: set[str] = set()
    blind_shas: set[str] = set()

    for row in manifest_rows:
        oid = row["id"]
        name = row["name"]
        name_l = name.lower()
        sha = row["front_sha256"]

        if row.get("label", "") != "":
            issues.append(f"Blind manifest label not empty for {name} ({oid})")
        if row.get("notes", "") != "":
            issues.append(f"Blind manifest notes not empty for {name} ({oid})")

        if oid in blind_oracle_ids:
            issues.append(f"Duplicate blind oracle_id: {oid} ({name})")
        if name_l in blind_names:
            issues.append(f"Duplicate blind name: {name}")
        if sha in blind_shas:
            issues.append(f"Duplicate blind front_sha256: {name}")

        if oid in dev_oracle_ids:
            issues.append(f"Dev/blind oracle_id overlap: {name} ({oid})")
        if name_l in dev_names:
            issues.append(f"Dev/blind name overlap: {name}")
        if sha in dev_shas:
            issues.append(f"Dev/blind front_sha256 overlap: {name}")

        blind_oracle_ids.add(oid)
        blind_names.add(name_l)
        blind_shas.add(sha)

    # Check against frozen PR #32 dev, PR #32 blind, and mechanics_audit.json
    v1_dev_path = benchmarks_root / "draw_development.json"
    if v1_dev_path.exists():
        v1_dev = json.loads(v1_dev_path.read_text(encoding="utf-8"))
        for name in v1_dev:
            nl = name.lower()
            if nl in dev_names:
                issues.append(f"v2 dev overlaps v1 draw_development.json: {name}")
            if nl in blind_names:
                issues.append(f"v2 blind overlaps v1 draw_development.json: {name}")

    v1_blind_path = benchmarks_root / "draw_review.csv"
    if v1_blind_path.exists():
        with v1_blind_path.open("r", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                oid = row["id"]
                name = row["name"]
                nl = name.lower()
                sha = row["front_sha256"]
                if oid in dev_oracle_ids or nl in dev_names or sha in dev_shas:
                    issues.append(f"v2 dev overlaps v1 draw_review.csv: {name}")
                if oid in blind_oracle_ids or nl in blind_names or sha in blind_shas:
                    issues.append(f"v2 blind overlaps v1 draw_review.csv: {name}")

    audit_path = benchmarks_root / "mechanics_audit.json"
    if audit_path.exists():
        audit = json.loads(audit_path.read_text(encoding="utf-8"))
        for key in ("challenges", "reviewed"):
            for entry in audit.get(key, []):
                name = entry["name"]
                nl = name.lower()
                if nl in dev_names:
                    issues.append(f"v2 dev overlaps mechanics_audit.json ({key}): {name}")
                if nl in blind_names:
                    issues.append(f"v2 blind overlaps mechanics_audit.json ({key}): {name}")

    return issues


def load_dev_nb_model(
    dev_cache_path: Path | None,
    benchmarks_root: Path = ROOT,
) -> DrawNB | None:
    """Load PR #32 dev cache and train DrawNB when provided; else return None."""
    if dev_cache_path is None:
        return None
    cache = json.loads(dev_cache_path.read_text(encoding="utf-8"))
    labels = json.loads((benchmarks_root / "draw_development.json").read_text(encoding="utf-8"))
    dev_map: dict[str, tuple[dict[str, Any], str, bool]] = {}
    for raw in cache["dev_raw"].values():
        card = normalize_scryfall_card(raw)
        if card and card["name"] in labels:
            name = card["name"]
            dev_map[name] = (card, front_text(card), bool(labels[name]))
    if dev_map.keys() != labels.keys():
        missing = sorted(labels.keys() - dev_map.keys())
        raise ValueError(f"Missing PR #32 dev cards in cache: {missing}")
    return train(dev_map)


def evaluate_draw_v2(
    dev_cases: list[dict[str, Any]],
    model: DrawNB | None = None,
) -> dict[str, Any]:
    """Evaluate baseline & grammar (plus ml & hybrid when model is supplied) on dev cases."""
    methods = ("baseline", "grammar", "ml", "hybrid") if model is not None else (
        "baseline",
        "grammar",
    )
    overall_rows: dict[str, list[tuple[bool, bool | None]]] = {m: [] for m in methods}
    stratum_rows: dict[str, dict[str, list[tuple[bool, bool | None]]]] = {
        s: {m: [] for m in methods} for s in ALL_STRATA
    }
    errors: dict[str, list[dict[str, Any]]] = {m: [] for m in methods}

    for case in dev_cases:
        card = case["card"]
        text = front_text(card)
        truth = bool(case["label"])
        stratum = case["stratum"]

        if model is not None:
            preds = classify(card, text, model)
        else:
            recipient = grammar(text)
            rule = None if recipient is None else recipient not in {"excluded", "absent"}
            preds = {"baseline": baseline(card), "grammar": rule}

        for m in methods:
            pred = preds[m]
            overall_rows[m].append((truth, pred))
            stratum_rows.setdefault(stratum, {k: [] for k in methods})[m].append((truth, pred))
            if pred != truth:
                outcome = "abstain" if pred is None else ("fp" if pred else "fn")
                errors[m].append(
                    {
                        "id": case["id"],
                        "name": case["name"],
                        "stratum": stratum,
                        "truth": truth,
                        "pred": pred,
                        "outcome": outcome,
                    }
                )

    return {
        "methods": list(methods),
        "total": len(dev_cases),
        "overall": {m: summarize_method(overall_rows[m]) for m in methods},
        "by_stratum": {
            s: {m: summarize_method(m_rows[m]) for m in methods}
            for s, m_rows in stratum_rows.items()
            if any(m_rows.values())
        },
        "errors": errors,
    }


def _pct(val: float | None) -> str:
    return "n/a" if val is None else f"{val * 100:.1f}%"


def format_markdown_report(evaluation: dict[str, Any]) -> str:
    """Format a concise Markdown summary table for CLI output and documentation."""
    methods = evaluation["methods"]
    lines = [
        f"## Stratified Draw v2 Dev Diagnostics (N = {evaluation['total']})",
        "",
        (
            "| Method | TP | FP | TN | FN | Abst (+ / -) "
            "| Prec | Rec | Spec | BalAcc | F1 | Cov | Acc |"
        ),
        (
            "| --- | ---: | ---: | ---: | ---: | :---: "
            "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |"
        ),
    ]
    for m in methods:
        s = evaluation["overall"][m]
        abst = f"{s['abstentions']} ({s['unknown_positive']}/{s['unknown_negative']})"
        lines.append(
            f"| `{m}` | {s['tp']} | {s['fp']} | {s['tn']} | {s['fn']} | {abst} "
            f"| {_pct(s['precision'])} | {_pct(s['recall'])} | {_pct(s['specificity'])} "
            f"| {_pct(s['balanced_accuracy'])} | {_pct(s['f1'])} "
            f"| {_pct(s['coverage'])} | {_pct(s['overall_accuracy'])} |"
        )

    lines.extend(["", "### By Stratum (Correct / Total, FP or FN or Abst)"])
    header = "| Stratum | " + " | ".join(f"`{m}`" for m in methods) + " |"
    sep = "| --- | " + " | ".join("---:" for _ in methods) + " |"
    lines.extend([header, sep])
    for stratum, m_map in evaluation["by_stratum"].items():
        cells = []
        for m in methods:
            s = m_map[m]
            cells.append(f"{s['correct']}/{s['total']} (ab={s['abstentions']})")
        lines.append(f"| `{stratum}` | " + " | ".join(cells) + " |")

    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Evaluate Stratified 50/50 Draw Evaluation Benchmark v2 dev corpus."
    )
    parser.add_argument("--dev", type=Path, default=DEFAULT_DEV_PATH)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST_PATH)
    parser.add_argument("--dev-cache", type=Path, default=None)
    parser.add_argument("--summary", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--check-disjoint", action="store_true")
    args = parser.parse_args(argv)

    dev_cases = load_draw_v2_dev(args.dev)
    manifest_rows = load_blind_manifest(args.manifest)

    if args.check_disjoint:
        issues = check_disjointness(dev_cases, manifest_rows)
        if issues:
            for issue in issues:
                print(f"[DISJOINTNESS ERROR] {issue}", file=sys.stderr)
            return 1
        print(
            f"[DISJOINTNESS OK] dev={len(dev_cases)}, blind={len(manifest_rows)}, "
            "0 internal or v1/audit overlaps."
        )

    model = load_dev_nb_model(args.dev_cache)
    evaluation = evaluate_draw_v2(dev_cases, model=model)

    if args.json:
        print(json.dumps(evaluation, indent=2))
    elif args.summary or not args.check_disjoint:
        print(format_markdown_report(evaluation))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

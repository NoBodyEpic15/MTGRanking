"""CLI and monotonic baseline regression checker for independent mechanics validation."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from benchmarks.validation.evaluator import evaluate_suite, load_cases
from benchmarks.validation.metrics import format_markdown_summary
from benchmarks.validation.schema import ValidationReport

DEFAULT_CASES_DIR = Path(__file__).with_name("cases")
DEFAULT_BASELINE_PATH = Path(__file__).with_name("baseline.json")


def check_baseline(
    report: ValidationReport, baseline_path: Path = DEFAULT_BASELINE_PATH
) -> list[str]:
    """Verify zero regressions on passing cases and zero new FPs or untracked failures.

    Fixes that turn formerly failing (`allowed_non_pass`) cases into `TP` or `TN` stay green.
    """
    baseline = json.loads(baseline_path.read_text("utf-8"))
    by_id = {r.id: r for r in report.results}
    must_pass = set(baseline.get("must_pass_ids", []))
    allowed_non_pass: dict[str, Any] = baseline.get("allowed_non_pass", {})
    violations: list[str] = []

    missing = sorted((must_pass | set(allowed_non_pass)) - set(by_id))
    if missing:
        violations.append(f"Missing baseline case IDs: {missing[:10]}")

    for cid in sorted(must_pass):
        row = by_id.get(cid)
        if row and row.outcome not in {"TP", "TN"}:
            violations.append(
                f"Regression on {cid}: expected TP/TN, got {row.outcome} ({row.reason})"
            )

    for cid, row in by_id.items():
        if row.outcome in {"TP", "TN"}:
            continue
        if cid in must_pass:
            continue
        if cid not in allowed_non_pass:
            violations.append(
                f"Untracked non-passing case {cid}: outcome={row.outcome} ({row.reason})"
            )
        elif row.outcome == "FP" and allowed_non_pass[cid].get("outcome") != "FP":
            violations.append(
                f"Severity escalation on {cid}: was {allowed_non_pass[cid].get('outcome')}, now FP"
            )

    max_fp_total = baseline.get("max_fp_total")
    if max_fp_total is not None and report.overall.fp > int(max_fp_total):
        violations.append(f"FP count {report.overall.fp} exceeds max_fp_total={max_fp_total}")

    for lvl, max_fp in (baseline.get("max_fp_by_level") or {}).items():
        bucket = report.by_level.get(lvl)
        if bucket and bucket.fp > int(max_fp):
            violations.append(f"Level {lvl} FP={bucket.fp} exceeds cap {max_fp}")

    return violations


def build_baseline_payload(report: ValidationReport, commit: str = "38caacd") -> dict[str, Any]:
    must_pass = sorted(r.id for r in report.results if r.outcome in {"TP", "TN"})
    allowed_non_pass = {
        r.id: {
            "outcome": r.outcome,
            "support_status": r.support_status,
            "note": r.tracking_note if hasattr(r, "tracking_note") else r.reason,
        }
        for r in sorted(report.results, key=lambda x: x.id)
        if r.outcome not in {"TP", "TN"}
    }
    return {
        "baseline_commit": commit,
        "case_count": report.case_count,
        "must_pass_ids": must_pass,
        "allowed_non_pass": allowed_non_pass,
        "max_fp_total": report.overall.fp,
        "max_fp_by_level": {lvl: b.fp for lvl, b in report.by_level.items()},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES_DIR)
    parser.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE_PATH)
    parser.add_argument("--summary", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--check-baseline", action="store_true")
    parser.add_argument("--write-baseline", action="store_true")
    parser.add_argument("--commit", default="38caacd")
    args = parser.parse_args(argv)

    cases = load_cases(args.cases)
    case_notes = {c.id: (c.tracking_note or c.rules_rationale) for c in cases}
    report = evaluate_suite(cases, corpus_name=args.cases.name)

    if args.write_baseline:
        payload = build_baseline_payload(report, commit=args.commit)
        for cid, entry in payload["allowed_non_pass"].items():
            entry["note"] = case_notes.get(cid, entry["note"])
        args.baseline.write_text(
            json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )

    if args.json:
        print(report.model_dump_json(indent=2))
    elif args.summary or not args.write_baseline:
        print(format_markdown_summary(report))

    if args.check_baseline:
        violations = check_baseline(report, args.baseline)
        if violations:
            print("\nBASELINE VIOLATIONS:")
            for v in violations:
                print(f"- {v}")
            return 1
        print("\nBaseline check PASSED (0 regressions, 0 untracked FPs/FNs).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

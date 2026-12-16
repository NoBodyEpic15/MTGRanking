"""Confusion-matrix, abstention, and coverage metric calculations."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence

from benchmarks.validation.schema import (
    ALL_CATEGORIES,
    ALL_LEVELS,
    CaseResult,
    MetricBucket,
    ValidationReport,
)


def compute_bucket(label: str, results: Sequence[CaseResult]) -> MetricBucket:
    total = len(results)
    tp = sum(1 for r in results if r.outcome == "TP")
    fp = sum(1 for r in results if r.outcome == "FP")
    tn = sum(1 for r in results if r.outcome == "TN")
    fn = sum(1 for r in results if r.outcome == "FN")
    abstained_positive = sum(
        1 for r in results if r.outcome == "ABSTAIN" and r.polarity == "positive"
    )
    abstained_negative = sum(
        1 for r in results if r.outcome == "ABSTAIN" and r.polarity == "negative"
    )
    abstained = abstained_positive + abstained_negative
    unsupported = sum(1 for r in results if r.outcome == "UNSUPPORTED")

    attempted = tp + fp + tn + fn
    precision = (tp / (tp + fp)) if (tp + fp) > 0 else None
    strict_recall_denom = tp + fn + abstained_positive
    recall = (tp / strict_recall_denom) if strict_recall_denom > 0 else None
    supported_recall = (tp / (tp + fn)) if (tp + fn) > 0 else None

    return MetricBucket(
        label=label,
        total=total,
        tp=tp,
        fp=fp,
        tn=tn,
        fn=fn,
        abstained=abstained,
        abstained_positive=abstained_positive,
        abstained_negative=abstained_negative,
        unsupported=unsupported,
        precision=round(precision, 4) if precision is not None else None,
        recall=round(recall, 4) if recall is not None else None,
        supported_recall=round(supported_recall, 4) if supported_recall is not None else None,
        abstention_rate=round((abstained / total) if total > 0 else 0.0, 4),
        unsupported_rate=round((unsupported / total) if total > 0 else 0.0, 4),
        attempted_coverage=round((attempted / total) if total > 0 else 0.0, 4),
        supported_pass_rate=round(((tp + tn) / total) if total > 0 else 0.0, 4),
        attempted_accuracy=round(attempted and ((tp + tn) / attempted), 4)
        if attempted > 0
        else None,
    )


def aggregate_report(corpus_name: str, results: Sequence[CaseResult]) -> ValidationReport:
    by_level_map: dict[str, list[CaseResult]] = defaultdict(list)
    by_category_map: dict[str, list[CaseResult]] = defaultdict(list)
    for row in results:
        by_level_map[row.level].append(row)
        by_category_map[row.category].append(row)

    by_level = {
        lvl: compute_bucket(lvl, by_level_map[lvl])
        for lvl in ALL_LEVELS
        if by_level_map[lvl]
    }
    by_category = {
        cat: compute_bucket(cat, by_category_map[cat])
        for cat in ALL_CATEGORIES
        if by_category_map[cat]
    }

    return ValidationReport(
        corpus_name=corpus_name,
        case_count=len(results),
        overall=compute_bucket("overall", results),
        by_level=by_level,
        by_category=by_category,
        results=list(results),
    )


def _fmt_pct(val: float | None) -> str:
    return "n/a" if val is None else f"{val * 100:.1f}%"


def format_markdown_summary(report: ValidationReport) -> str:
    lines: list[str] = [
        f"# Validation Report: {report.corpus_name} (N={report.case_count})",
        "",
        "## Overall",
        (
            f"- TP={report.overall.tp} | FP={report.overall.fp} | TN={report.overall.tn} | "
            f"FN={report.overall.fn} | ABSTAIN={report.overall.abstained} "
            f"(+{report.overall.abstained_positive}/-{report.overall.abstained_negative}) | "
            f"UNSUPPORTED={report.overall.unsupported}"
        ),
        (
            f"- Precision={_fmt_pct(report.overall.precision)} | "
            f"Strict Recall={_fmt_pct(report.overall.recall)} | "
            f"Supported Recall={_fmt_pct(report.overall.supported_recall)} | "
            f"Attempted Coverage={_fmt_pct(report.overall.attempted_coverage)} | "
            f"Attempted Accuracy={_fmt_pct(report.overall.attempted_accuracy)}"
        ),
        "",
        "## By Evaluation Level (A-E)",
        "| Level | N | TP | FP | TN | FN | ABSTAIN | UNSUP | Prec | Strict Rec | Cov | Acc |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for lvl, bucket in report.by_level.items():
        lines.append(
            f"| `{lvl}` | {bucket.total} | {bucket.tp} | {bucket.fp} | {bucket.tn} | "
            f"{bucket.fn} | {bucket.abstained} | {bucket.unsupported} | "
            f"{_fmt_pct(bucket.precision)} | {_fmt_pct(bucket.recall)} | "
            f"{_fmt_pct(bucket.attempted_coverage)} | {_fmt_pct(bucket.attempted_accuracy)} |"
        )
    lines.extend(
        [
            "",
            "## By Mechanic Category (1-15)",
            "| Category | N | TP | FP | TN | FN | ABSTAIN | UNSUP | Prec | Strict Rec | Acc |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for cat, bucket in report.by_category.items():
        lines.append(
            f"| `{cat}` | {bucket.total} | {bucket.tp} | {bucket.fp} | {bucket.tn} | "
            f"{bucket.fn} | {bucket.abstained} | {bucket.unsupported} | "
            f"{_fmt_pct(bucket.precision)} | {_fmt_pct(bucket.recall)} | "
            f"{_fmt_pct(bucket.attempted_accuracy)} |"
        )
    return "\n".join(lines)

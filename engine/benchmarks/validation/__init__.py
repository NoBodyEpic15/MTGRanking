"""Independent, zero-network mechanics validation framework (Levels A-E)."""

from benchmarks.validation.evaluator import evaluate_case, evaluate_suite, load_cases
from benchmarks.validation.metrics import aggregate_report, format_markdown_summary
from benchmarks.validation.schema import (
    CaseResult,
    EvaluationLevel,
    MechanicCategory,
    MetricBucket,
    Outcome,
    Polarity,
    SupportStatus,
    ValidationCase,
    ValidationReport,
)

__all__ = [
    "CaseResult",
    "EvaluationLevel",
    "MechanicCategory",
    "MetricBucket",
    "Outcome",
    "Polarity",
    "SupportStatus",
    "ValidationCase",
    "ValidationReport",
    "aggregate_report",
    "evaluate_case",
    "evaluate_suite",
    "format_markdown_summary",
    "load_cases",
]

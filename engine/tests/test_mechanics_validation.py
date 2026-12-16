"""Pytest suite for corpus integrity, metrics, and monotonic mechanics regression checks."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from benchmarks.validation.evaluator import evaluate_suite, load_cases
from benchmarks.validation.metrics import aggregate_report, compute_bucket
from benchmarks.validation.runner import (
    DEFAULT_BASELINE_PATH,
    DEFAULT_CASES_DIR,
    check_baseline,
    main,
)
from benchmarks.validation.schema import ALL_CATEGORIES, ALL_LEVELS, CaseResult


def test_validation_corpus_integrity():
    cases = load_cases(DEFAULT_CASES_DIR)
    assert len(cases) >= 180

    ids = [c.id for c in cases]
    assert len(ids) == len(set(ids)), "Duplicate case IDs detected"

    by_cat = Counter(c.category for c in cases)
    for cat in ALL_CATEGORIES:
        assert by_cat[cat] >= 10, f"Category {cat} has only {by_cat[cat]} cases"

    by_lvl = Counter(c.level for c in cases)
    for lvl in ALL_LEVELS:
        assert by_lvl[lvl] >= 25, f"Level {lvl} has only {by_lvl[lvl]} cases"

    negatives = sum(1 for c in cases if c.polarity == "negative")
    assert negatives / len(cases) >= 0.35, "Need meaningful negative/adversarial balance"


def test_metrics_formulas_and_false_positive_never_hidden():
    rows = [
        CaseResult(
            id="t1",
            title="tp",
            category="mana_and_ramp",
            level="A_oracle_interpretation",
            polarity="positive",
            support_status="supported",
            evaluator_kind="A_signal",
            outcome="TP",
            passed=True,
            reason="",
        ),
        CaseResult(
            id="t2",
            title="fp on unsupported negative",
            category="anti_synergies",
            level="E_contextual_interaction",
            polarity="negative",
            support_status="unsupported_mechanic",
            evaluator_kind="E_synergy_graph",
            outcome="FP",
            passed=False,
            reason="",
        ),
        CaseResult(
            id="t3",
            title="tn",
            category="mana_and_ramp",
            level="C_legal_action",
            polarity="negative",
            support_status="supported",
            evaluator_kind="C_lab_legality",
            outcome="TN",
            passed=True,
            reason="",
        ),
        CaseResult(
            id="t4",
            title="abstain pos",
            category="equipment_and_auras",
            level="B_structured_representation",
            polarity="positive",
            support_status="known_limitation",
            evaluator_kind="B_mechanics_describe",
            outcome="ABSTAIN",
            passed=False,
            reason="",
        ),
        CaseResult(
            id="t5",
            title="unsup pos",
            category="anti_synergies",
            level="E_contextual_interaction",
            polarity="positive",
            support_status="unsupported_mechanic",
            evaluator_kind="E_anti_synergy",
            outcome="UNSUPPORTED",
            passed=False,
            reason="",
        ),
    ]
    bucket = compute_bucket("unit", rows)
    assert bucket.tp == 1
    assert bucket.fp == 1
    assert bucket.tn == 1
    assert bucket.fn == 0
    assert bucket.abstained == 1
    assert bucket.abstained_positive == 1
    assert bucket.unsupported == 1
    assert bucket.precision == 0.5
    assert bucket.recall == 0.5
    assert bucket.supported_recall == 1.0
    assert bucket.attempted_coverage == 0.6
    assert bucket.attempted_accuracy == 0.6667

    empty = compute_bucket("empty", [])
    assert empty.precision is None
    assert empty.recall is None
    assert empty.attempted_accuracy is None

    rep = aggregate_report("unit", rows)
    assert rep.case_count == 5


def test_no_passing_regressions_or_new_false_positives():
    cases = load_cases(DEFAULT_CASES_DIR)
    report = evaluate_suite(cases, corpus_name="dev")
    violations = check_baseline(report, Path(DEFAULT_BASELINE_PATH))
    assert not violations, "Baseline regression check failed:\n" + "\n".join(violations)


def test_runner_cli_check_baseline_exit_zero():
    assert main(["--summary", "--check-baseline"]) == 0

"""Integrity and unit tests for Stratified 50/50 Draw Evaluation Benchmark v2."""

from __future__ import annotations

import csv
import hashlib
from collections import Counter

from benchmarks.draw_methods import DrawNB
from benchmarks.draw_study import fingerprint
from benchmarks.validation.draw_v2_eval import (
    ALL_STRATA,
    DEFAULT_DEV_PATH,
    DEFAULT_MANIFEST_PATH,
    STRATA_NEGATIVE,
    STRATA_POSITIVE,
    check_disjointness,
    evaluate_draw_v2,
    front_sha256,
    front_text,
    load_blind_manifest,
    load_draw_v2_dev,
    summarize_method,
)


def test_draw_v2_dev_corpus_balance_and_integrity() -> None:
    cases = load_draw_v2_dev(DEFAULT_DEV_PATH)
    assert len(cases) == 60
    assert sum(1 for c in cases if c["label"] is True) == 30
    assert sum(1 for c in cases if c["label"] is False) == 30

    stratum_counts = Counter(c["stratum"] for c in cases)
    assert set(stratum_counts.keys()) == set(ALL_STRATA)
    for stratum in ALL_STRATA:
        assert stratum_counts[stratum] == 5

    ids: set[str] = set()
    oracle_ids: set[str] = set()
    names: set[str] = set()
    fps: set[str] = set()

    for case in cases:
        card = case["card"]
        ft = front_text(card)
        assert case["front_sha256"] == front_sha256(ft)
        assert card["legalities"].get("commander") == "legal"
        if case["stratum"] in STRATA_POSITIVE:
            assert case["label"] is True
        else:
            assert case["stratum"] in STRATA_NEGATIVE
            assert case["label"] is False

        assert case["id"] not in ids
        assert case["oracle_id"] not in oracle_ids
        assert case["name"].lower() not in names
        assert fingerprint(ft) not in fps

        ids.add(case["id"])
        oracle_ids.add(case["oracle_id"])
        names.add(case["name"].lower())
        fps.add(fingerprint(ft))


def test_draw_v2_blind_manifest_integrity() -> None:
    with DEFAULT_MANIFEST_PATH.open("r", encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        assert header == ["id", "name", "front_sha256", "label", "notes"]

    rows = load_blind_manifest(DEFAULT_MANIFEST_PATH)
    assert len(rows) == 60

    oracle_ids = [r["id"] for r in rows]
    names = [r["name"].lower() for r in rows]
    hashes = [r["front_sha256"] for r in rows]

    assert len(set(oracle_ids)) == 60
    assert len(set(names)) == 60
    assert len(set(hashes)) == 60

    for row in rows:
        assert row["label"] == ""
        assert row["notes"] == ""
        assert len(row["front_sha256"]) == 64

    expected_order = sorted(
        oracle_ids,
        key=lambda oid: hashlib.sha256(f"draw-v2:{oid}".encode()).hexdigest(),
    )
    assert oracle_ids == expected_order


def test_draw_v2_zero_overlap_with_v1_and_audit() -> None:
    dev_cases = load_draw_v2_dev(DEFAULT_DEV_PATH)
    manifest_rows = load_blind_manifest(DEFAULT_MANIFEST_PATH)
    assert check_disjointness(dev_cases, manifest_rows) == []


def test_summarize_method_metrics_formulas() -> None:
    rows: list[tuple[bool, bool | None]] = [
        (True, True),
        (True, True),
        (True, False),
        (True, None),
        (False, False),
        (False, False),
        (False, True),
        (False, None),
    ]
    summary = summarize_method(rows)
    assert summary["tp"] == 2
    assert summary["fp"] == 1
    assert summary["tn"] == 2
    assert summary["fn"] == 1
    assert summary["unknown_positive"] == 1
    assert summary["unknown_negative"] == 1
    assert summary["abstentions"] == 2
    assert summary["total"] == 8
    assert summary["attempted"] == 6
    assert summary["correct"] == 4
    assert summary["overall_accuracy"] == 0.5
    assert summary["attempted_accuracy"] == round(4 / 6, 4)
    assert summary["coverage"] == 0.75
    assert summary["precision"] == round(2 / 3, 4)
    assert summary["recall"] == 0.5
    assert summary["specificity"] == 0.5
    assert summary["balanced_accuracy"] == 0.5
    assert summary["f1"] == round(2 * (2 / 3) * 0.5 / ((2 / 3) + 0.5), 4)

    all_abstain = summarize_method([(True, None), (False, None)])
    assert all_abstain["precision"] is None
    assert all_abstain["attempted_accuracy"] is None
    assert all_abstain["recall"] == 0.0
    assert all_abstain["specificity"] == 0.0
    assert all_abstain["balanced_accuracy"] == 0.0
    assert all_abstain["f1"] is None
    assert all_abstain["coverage"] == 0.0


def test_evaluate_draw_v2_offline_runs_cleanly() -> None:
    dev_cases = load_draw_v2_dev(DEFAULT_DEV_PATH)
    result = evaluate_draw_v2(dev_cases, model=None)
    assert result["methods"] == ["baseline", "grammar"]
    assert result["total"] == 60
    assert set(result["by_stratum"].keys()) == set(ALL_STRATA)
    for method in ("baseline", "grammar"):
        metrics = result["overall"][method]
        assert metrics["total"] == 60
        assert metrics["positives"] == 30
        assert metrics["negatives"] == 30
        assert (
            metrics["tp"]
            + metrics["fp"]
            + metrics["tn"]
            + metrics["fn"]
            + metrics["abstentions"]
            == 60
        )


def test_evaluate_draw_v2_with_synthetic_nb_model() -> None:
    dev_cases = load_draw_v2_dev(DEFAULT_DEV_PATH)[:6]
    synthetic_model = DrawNB(
        [
            ("Draw a card. Draw two cards.", True),
            ("Target opponent draws a card. You gain 7 life.", False),
        ]
    )
    result = evaluate_draw_v2(dev_cases, model=synthetic_model)
    assert result["methods"] == ["baseline", "grammar", "ml", "hybrid"]
    for method in ("ml", "hybrid"):
        assert result["overall"][method]["total"] == 6
        assert result["overall"][method]["coverage"] == 1.0

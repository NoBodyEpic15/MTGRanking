from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from benchmarks.validation.boardwipe_eval import (
    EXPECTED_COLUMNS,
    RecoveryObservation,
    compute_paired_control_gap,
    kaplan_meier_recovery,
    load_log_observations,
    main,
    run_current_simulator_baseline,
    score_predictions,
    summarize_recovery,
    validate_log_file,
    validate_log_rows,
    wilson_interval,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
TEMPLATE_CSV = REPO_ROOT / "docs" / "validation" / "boardwipe_recovery_log_template.csv"


def _make_row(**overrides: str) -> dict[str, str]:
    base = {
        "game_id": "G-001",
        "session_id": "S-001",
        "split": "dev",
        "deck_id": "precon_simic_base",
        "deck_version": "v1.0",
        "commander_name": "Kiora, Sovereign of the Deep",
        "archetype": "creature_gowide",
        "pod_bracket": "2",
        "seat_order": "1",
        "wipe_event_num": "1",
        "wipe_turn_self": "5",
        "wipe_type": "creature_destroy",
        "protection_outcome": "none",
        "pre_wipe_established": "true",
        "pre_wipe_mana_sources": "5",
        "pre_wipe_hand_size": "3",
        "pre_wipe_creatures": "3",
        "pre_wipe_nonland_engines": "1",
        "pre_wipe_commander_in_play": "true",
        "commander_tax_after_wipe": "2",
        "recovery_criterion_id": "REC-CREATURE",
        "recovered": "true",
        "own_turns_to_recovery": "2",
        "censored_reason": "none",
        "notes": "",
    }
    base.update(overrides)
    return base


def _write_csv(
    path: Path,
    rows: list[dict[str, str]],
    columns: tuple[str, ...] = EXPECTED_COLUMNS,
) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(columns))
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def test_empty_template_csv_matches_expected_schema() -> None:
    assert TEMPLATE_CSV.exists()
    with TEMPLATE_CSV.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        assert tuple(reader.fieldnames or ()) == EXPECTED_COLUMNS
        assert list(reader) == []

    res = validate_log_file(TEMPLATE_CSV)
    assert res.valid is True
    assert res.row_count == 0
    assert res.split_counts == {}
    assert res.errors == ()
    assert res.warnings == ()


def test_validate_log_rows_accepts_disjoint_dev_and_holdout_and_warns_tax() -> None:
    rows = [
        _make_row(
            game_id="G-DEV-1",
            session_id="S-DEV",
            split="dev",
            commander_tax_after_wipe="0",
        ),
        _make_row(
            game_id="G-DEV-2",
            session_id="S-DEV",
            split="dev",
            archetype="noncreature_engine",
            recovery_criterion_id="REC-NONCREATURE",
            pre_wipe_established="false",
            pre_wipe_commander_in_play="false",
            commander_tax_after_wipe="0",
            recovered="false",
            own_turns_to_recovery="",
            censored_reason="horizon_reached",
        ),
        _make_row(
            game_id="G-HOLD-1",
            session_id="S-HOLD",
            split="holdout",
            protection_outcome="saved_board",
            commander_tax_after_wipe="0",
            recovered="true",
            own_turns_to_recovery="0",
        ),
    ]
    res = validate_log_rows(EXPECTED_COLUMNS, rows)
    assert res.valid is True
    assert res.row_count == 3
    assert res.split_counts == {"dev": 2, "holdout": 1}
    assert res.errors == ()
    assert len(res.warnings) == 1
    assert "commander_tax_after_wipe=0" in res.warnings[0]


def test_validate_log_rows_rejects_bad_headers_extra_columns_invariants_and_dupes() -> None:
    bad_header = validate_log_rows(["game_id", "split"], [])
    assert bad_header.valid is False
    assert any("Header mismatch" in e for e in bad_header.errors)

    bad_rows = [
        {
            **_make_row(
                game_id="",
                split="staging",
                archetype="noncreature_engine",
                recovery_criterion_id="REC-CREATURE",
                pod_bracket="6",
                seat_order="5",
                commander_tax_after_wipe="1",
                recovered="true",
                own_turns_to_recovery="2",
                censored_reason="pod_ended",
            ),
            None: ["overflow"],  # type: ignore[dict-item]
        },
        _make_row(
            game_id="G-DUP",
            wipe_event_num="1",
            recovered="false",
            own_turns_to_recovery="2",
            censored_reason="none",
        ),
        _make_row(
            game_id="G-DUP",
            wipe_event_num="1",
            recovered="true",
            own_turns_to_recovery="1",
            censored_reason="none",
        ),
    ]
    res = validate_log_rows(EXPECTED_COLUMNS, bad_rows)
    assert res.valid is False
    joined = "\n".join(res.errors)
    assert "extra columns beyond header" in joined
    assert "missing required identifier 'game_id'" in joined
    assert "invalid split 'staging'" in joined
    assert "mismatches archetype" in joined
    assert "pod_bracket=6 outside 1..5" in joined
    assert "seat_order=5 outside 1..4" in joined
    assert "commander_tax_after_wipe=1 must be an even integer" in joined
    assert "recovered='true' requires censored_reason='none'" in joined
    assert "recovered='false' requires empty own_turns_to_recovery" in joined
    assert "recovered='false' requires non-'none' censored_reason" in joined
    assert "duplicate (game_id, wipe_event_num)=('G-DUP', 1)" in joined


def test_validate_log_rows_rejects_session_and_game_split_leakage() -> None:
    rows = [
        _make_row(game_id="G-1", session_id="SHARED-SESSION", split="dev"),
        _make_row(game_id="G-1", session_id="SHARED-SESSION", split="holdout", wipe_event_num="2"),
    ]
    res = validate_log_rows(EXPECTED_COLUMNS, rows)
    assert res.valid is False
    assert any("session_id 'SHARED-SESSION'" in e for e in res.errors)
    assert any("game_id 'G-1'" in e for e in res.errors)


def test_kaplan_meier_and_wilson_ci_exact() -> None:
    with pytest.raises(ValueError, match="total must be positive"):
        wilson_interval(0, 0)

    obs = [
        RecoveryObservation(True, True, 1, 1),
        RecoveryObservation(True, True, 1, 1),
        RecoveryObservation(
            established=True,
            recovered=False,
            turns_to_recovery=None,
            observed_turns=1,
            censored_reason="player_eliminated",
        ),
        RecoveryObservation(True, True, 2, 2),
        RecoveryObservation(True, True, 2, 2),
        RecoveryObservation(
            established=True,
            recovered=False,
            turns_to_recovery=None,
            observed_turns=3,
            censored_reason="pod_ended",
        ),
        RecoveryObservation(
            established=False,
            recovered=True,
            turns_to_recovery=0,
            observed_turns=0,
        ),
        RecoveryObservation(
            established=False,
            recovered=False,
            turns_to_recovery=None,
            observed_turns=6,
            censored_reason="horizon_reached",
        ),
    ]
    summary = summarize_recovery(obs, checkpoints=(0, 1, 2, 3, 4, 6))
    assert summary.n_total == 8
    assert summary.n_established == 6
    assert summary.n_unestablished == 2
    assert summary.pct_unestablished == 0.25
    assert summary.n_recovered == 4
    assert summary.n_censored == 2
    assert summary.censored_by_reason == {"player_eliminated": 1, "pod_ended": 1}
    assert summary.median_turns_to_recovery == 2

    cps = {cp.turn: cp for cp in summary.checkpoints}
    assert cps[0].at_risk == 6
    assert cps[0].events_at_turn == 0
    assert cps[0].km_recovery == 0.0

    assert cps[1].at_risk == 6
    assert cps[1].events_at_turn == 2
    assert cps[1].km_recovery == pytest.approx(0.3333, abs=1e-4)
    assert cps[1].raw_recovery_rate == pytest.approx(0.3333, abs=1e-4)
    assert (cps[1].wilson_low, cps[1].wilson_high) == wilson_interval(2, 6)

    assert cps[2].at_risk == 3
    assert cps[2].events_at_turn == 2
    assert cps[2].km_recovery == pytest.approx(0.7778, abs=1e-4)
    assert cps[2].raw_recovery_rate == pytest.approx(0.6667, abs=1e-4)
    assert (cps[2].wilson_low, cps[2].wilson_high) == wilson_interval(4, 6)

    assert cps[3].at_risk == 1
    assert cps[3].events_at_turn == 0
    assert cps[3].km_recovery == pytest.approx(0.7778, abs=1e-4)

    med_only, _ = kaplan_meier_recovery(obs, checkpoints=(1, 2))
    assert med_only == 2


def test_paired_control_gap_and_score_predictions() -> None:
    gap = compute_paired_control_gap({0: 1.0, 1: 1.0, 2: 1.0}, {1: 0.4, 2: 0.75})
    assert gap == {1: 0.6, 2: 0.25}

    empty_summary = summarize_recovery([], checkpoints=(1, 2))
    assert score_predictions({1: 0.5}, empty_summary) == {
        "mae_checkpoints": None,
        "rmse_checkpoints": None,
        "max_abs_error": None,
        "median_turn_error": None,
    }

    obs = [
        RecoveryObservation(True, True, 1, 1),
        RecoveryObservation(True, True, 2, 2),
    ]
    summary = summarize_recovery(obs, checkpoints=(1, 2))
    metrics = score_predictions({1: 0.6, 2: 0.8}, summary, predicted_median=2.0)
    assert metrics["mae_checkpoints"] == pytest.approx(0.15, abs=1e-4)
    assert metrics["rmse_checkpoints"] == pytest.approx(0.1581, abs=1e-4)
    assert metrics["max_abs_error"] == pytest.approx(0.2, abs=1e-4)
    assert metrics["median_turn_error"] == pytest.approx(1.0, abs=1e-4)


def test_holdout_guard_in_loader_and_cli(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    log_path = tmp_path / "boardwipe_logs.csv"
    _write_csv(
        log_path,
        [
            _make_row(game_id="G-DEV", session_id="S-DEV", split="dev", own_turns_to_recovery="1"),
            _make_row(
                game_id="G-HOLD",
                session_id="S-HOLD",
                split="holdout",
                own_turns_to_recovery="3",
            ),
        ],
    )

    with pytest.raises(PermissionError, match="--allow-holdout"):
        load_log_observations(log_path, split="holdout")
    with pytest.raises(PermissionError, match="--allow-holdout"):
        load_log_observations(log_path, split="all")

    dev_obs, res = load_log_observations(log_path, split="dev")
    assert res.valid is True
    assert len(dev_obs) == 1
    assert dev_obs[0].turns_to_recovery == 1

    assert main(["validate", str(TEMPLATE_CSV)]) == 0
    assert "Validation PASSED" in capsys.readouterr().out

    assert main(["summarize", str(log_path), "--split", "holdout"]) == 1
    assert "ERROR:" in capsys.readouterr().err

    assert (
        main(["summarize", str(log_path), "--split", "holdout", "--allow-holdout", "--json"])
        == 0
    )
    payload = json.loads(capsys.readouterr().out)
    assert payload["split"] == "holdout"
    assert payload["overall"]["median_turns_to_recovery"] == 3


def test_baseline_sim_smoke_and_repeatability() -> None:
    run_a = run_current_simulator_baseline(iterations=20, seed=61703, wipe_turn=5, turns=11)
    run_b = run_current_simulator_baseline(iterations=20, seed=61703, wipe_turn=5, turns=11)
    assert run_a == run_b
    assert len(run_a["decks"]) == 3
    for deck in run_a["decks"]:
        assert deck["unmeasured_in_current_sim"] is True
        assert 0 <= deck["established_before_wipe"] <= 20
        assert set(deck["proxy_km_wipe"]) == {0, 1, 2, 3, 4, 6}
        for val in deck["proxy_km_wipe"].values():
            assert 0.0 <= val <= 1.0

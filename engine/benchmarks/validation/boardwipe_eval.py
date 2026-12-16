"""Validation, Kaplan-Meier scoring, and simulator baseline harness for boardwipe recovery."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np

EXPECTED_COLUMNS: tuple[str, ...] = (
    "game_id",
    "session_id",
    "split",
    "deck_id",
    "deck_version",
    "commander_name",
    "archetype",
    "pod_bracket",
    "seat_order",
    "wipe_event_num",
    "wipe_turn_self",
    "wipe_type",
    "protection_outcome",
    "pre_wipe_established",
    "pre_wipe_mana_sources",
    "pre_wipe_hand_size",
    "pre_wipe_creatures",
    "pre_wipe_nonland_engines",
    "pre_wipe_commander_in_play",
    "commander_tax_after_wipe",
    "recovery_criterion_id",
    "recovered",
    "own_turns_to_recovery",
    "censored_reason",
    "notes",
)

VALID_SPLITS: frozenset[str] = frozenset({"dev", "holdout"})
ARCHETYPE_CRITERION: dict[str, str] = {
    "creature_gowide": "REC-CREATURE",
    "polymorph_cheat": "REC-POLYMORPH",
    "noncreature_engine": "REC-NONCREATURE",
    "big_mana_ramp": "REC-RAMP",
    "graveyard_recursion": "REC-GRAVEYARD",
}
VALID_WIPE_TYPES: frozenset[str] = frozenset(
    {
        "creature_destroy",
        "creature_exile",
        "creature_damage_neg",
        "nonland_wipe",
        "artifact_enchant_wipe",
        "mass_bounce",
    }
)
VALID_PROTECTION: frozenset[str] = frozenset(
    {
        "none",
        "countered",
        "saved_board",
        "saved_commander",
        "regenerated_or_phase",
    }
)
VALID_CENSORED: frozenset[str] = frozenset(
    {
        "none",
        "player_eliminated",
        "pod_ended",
        "wipe_cascade",
        "horizon_reached",
    }
)
DEFAULT_CHECKPOINTS: tuple[int, ...] = (0, 1, 2, 3, 4, 6)
DEFAULT_HORIZON: int = 6

SAMPLE_DECK_ARCHETYPES: tuple[tuple[str, str, str], ...] = (
    ("precon_simic_base", "creature_gowide", "REC-CREATURE"),
    ("jace_polymorph_base", "polymorph_cheat", "REC-POLYMORPH"),
    ("cedh_blue_farm_base", "noncreature_engine", "REC-NONCREATURE"),
)


@dataclass(frozen=True)
class LogValidationResult:
    valid: bool
    row_count: int
    sha256: str
    split_counts: dict[str, int]
    errors: tuple[str, ...]
    warnings: tuple[str, ...]


@dataclass(frozen=True)
class RecoveryObservation:
    established: bool
    recovered: bool
    turns_to_recovery: int | None
    observed_turns: int
    censored_reason: str = "none"
    archetype: str = ""
    wipe_type: str = ""


@dataclass(frozen=True)
class CheckpointSummary:
    turn: int
    at_risk: int
    events_at_turn: int
    km_recovery: float | None
    raw_recovery_rate: float | None
    wilson_low: float | None
    wilson_high: float | None


@dataclass(frozen=True)
class RecoverySummary:
    n_total: int
    n_established: int
    n_unestablished: int
    pct_unestablished: float | None
    n_recovered: int
    n_censored: int
    censored_by_reason: dict[str, int]
    median_turns_to_recovery: int | None
    checkpoints: tuple[CheckpointSummary, ...]


def wilson_interval(
    successes: int, total: int, z: float = 1.959963984540054
) -> tuple[float, float]:
    """Return exact 95% Wilson score interval clamped to [0.0, 1.0]."""
    if total <= 0:
        raise ValueError("total must be positive for Wilson confidence interval")
    if successes < 0 or successes > total:
        raise ValueError("successes must lie within [0, total]")
    p = successes / total
    z2 = z * z
    denom = 1.0 + z2 / total
    center = (p + z2 / (2.0 * total)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * total)) / total)) / denom
    return round(max(0.0, center - half), 4), round(min(1.0, center + half), 4)


def _parse_int(
    raw: str, *, field_name: str, row_num: int, errors: list[str], minimum: int = 0
) -> int | None:
    val = raw.strip()
    if not val:
        errors.append(f"Row {row_num}: missing integer '{field_name}'")
        return None
    try:
        parsed = int(val)
    except ValueError:
        errors.append(f"Row {row_num}: non-integer '{field_name}'={raw!r}")
        return None
    if parsed < minimum:
        errors.append(f"Row {row_num}: '{field_name}'={parsed} < {minimum}")
        return None
    return parsed


def _parse_bool(raw: str, *, field_name: str, row_num: int, errors: list[str]) -> bool | None:
    val = raw.strip()
    if val not in {"true", "false"}:
        errors.append(f"Row {row_num}: '{field_name}' must be 'true' or 'false', got {raw!r}")
        return None
    return val == "true"


def validate_log_rows(
    header: Sequence[str] | None,
    rows: Iterable[dict[str, str]],
    *,
    sha256: str = "",
) -> LogValidationResult:
    """Validate CSV headers, column types/enums, recovery invariants, and dev/holdout separation."""
    errors: list[str] = []
    warnings: list[str] = []
    split_counts: Counter[str] = Counter()

    if header is None:
        return LogValidationResult(False, 0, sha256, {}, ("Missing CSV header row",), ())
    if tuple(header) != EXPECTED_COLUMNS:
        missing = [c for c in EXPECTED_COLUMNS if c not in header]
        extra = [c for c in header if c not in EXPECTED_COLUMNS]
        errors.append(
            f"Header mismatch: expected {len(EXPECTED_COLUMNS)} columns, got {len(header)} "
            f"(missing={missing}, extra={extra})"
        )
        return LogValidationResult(False, 0, sha256, {}, tuple(errors), ())

    seen_events: set[tuple[str, int]] = set()
    session_splits: dict[str, set[str]] = {}
    game_splits: dict[str, set[str]] = {}
    row_count = 0

    for idx, row in enumerate(rows, start=2):
        row_count += 1
        if None in row:
            errors.append(f"Row {idx}: extra columns beyond header")

        def get(col: str, _row: dict[str, str] = row) -> str:
            return (_row.get(col) or "").strip()

        game_id = get("game_id")
        session_id = get("session_id")
        split = get("split")
        deck_id = get("deck_id")
        deck_version = get("deck_version")
        commander_name = get("commander_name")
        archetype = get("archetype")
        wipe_type = get("wipe_type")
        protection = get("protection_outcome")
        criterion_id = get("recovery_criterion_id")
        censored_reason = get("censored_reason")
        turns_raw = get("own_turns_to_recovery")

        for req_name, req_val in (
            ("game_id", game_id),
            ("session_id", session_id),
            ("deck_id", deck_id),
            ("deck_version", deck_version),
            ("commander_name", commander_name),
        ):
            if not req_val:
                errors.append(f"Row {idx}: missing required identifier '{req_name}'")

        if split not in VALID_SPLITS:
            errors.append(f"Row {idx}: invalid split {split!r}")
        else:
            split_counts[split] += 1
            if session_id:
                session_splits.setdefault(session_id, set()).add(split)
            if game_id:
                game_splits.setdefault(game_id, set()).add(split)

        expected_criterion = ARCHETYPE_CRITERION.get(archetype)
        if expected_criterion is None:
            errors.append(f"Row {idx}: invalid archetype {archetype!r}")
        elif criterion_id != expected_criterion:
            errors.append(
                f"Row {idx}: recovery_criterion_id {criterion_id!r} mismatches "
                f"archetype {archetype!r} (expected {expected_criterion!r})"
            )

        bracket = _parse_int(
            get("pod_bracket"),
            field_name="pod_bracket",
            row_num=idx,
            errors=errors,
            minimum=1,
        )
        if bracket is not None and bracket > 5:
            errors.append(f"Row {idx}: pod_bracket={bracket} outside 1..5")

        seat = _parse_int(
            get("seat_order"),
            field_name="seat_order",
            row_num=idx,
            errors=errors,
            minimum=1,
        )
        if seat is not None and seat > 4:
            errors.append(f"Row {idx}: seat_order={seat} outside 1..4")

        event_num = _parse_int(
            get("wipe_event_num"),
            field_name="wipe_event_num",
            row_num=idx,
            errors=errors,
            minimum=1,
        )
        _parse_int(
            get("wipe_turn_self"),
            field_name="wipe_turn_self",
            row_num=idx,
            errors=errors,
            minimum=1,
        )

        if game_id and event_num is not None:
            event_key = (game_id, event_num)
            if event_key in seen_events:
                errors.append(f"Row {idx}: duplicate (game_id, wipe_event_num)={event_key}")
            seen_events.add(event_key)

        if wipe_type not in VALID_WIPE_TYPES:
            errors.append(f"Row {idx}: invalid wipe_type {wipe_type!r}")
        if protection not in VALID_PROTECTION:
            errors.append(f"Row {idx}: invalid protection_outcome {protection!r}")
        if censored_reason not in VALID_CENSORED:
            errors.append(f"Row {idx}: invalid censored_reason {censored_reason!r}")

        _parse_bool(
            get("pre_wipe_established"),
            field_name="pre_wipe_established",
            row_num=idx,
            errors=errors,
        )
        for int_field in (
            "pre_wipe_mana_sources",
            "pre_wipe_hand_size",
            "pre_wipe_creatures",
            "pre_wipe_nonland_engines",
        ):
            _parse_int(get(int_field), field_name=int_field, row_num=idx, errors=errors)
        cmd_in_play = _parse_bool(
            get("pre_wipe_commander_in_play"),
            field_name="pre_wipe_commander_in_play",
            row_num=idx,
            errors=errors,
        )
        tax = _parse_int(
            get("commander_tax_after_wipe"),
            field_name="commander_tax_after_wipe",
            row_num=idx,
            errors=errors,
        )
        if tax is not None and tax % 2 != 0:
            errors.append(f"Row {idx}: commander_tax_after_wipe={tax} must be an even integer")

        wipe_hits_commander = wipe_type in {
            "creature_destroy",
            "creature_exile",
            "creature_damage_neg",
            "nonland_wipe",
        }
        if cmd_in_play is True and protection == "none" and wipe_hits_commander and tax == 0:
            warnings.append(
                f"Row {idx}: commander was in play without protection during {wipe_type} "
                "yet commander_tax_after_wipe=0"
            )

        recovered = _parse_bool(
            get("recovered"), field_name="recovered", row_num=idx, errors=errors
        )
        if recovered is True:
            _parse_int(turns_raw, field_name="own_turns_to_recovery", row_num=idx, errors=errors)
            if censored_reason != "none":
                errors.append(
                    f"Row {idx}: recovered='true' requires censored_reason='none', "
                    f"got {censored_reason!r}"
                )
        elif recovered is False:
            if turns_raw != "":
                errors.append(
                    f"Row {idx}: recovered='false' requires empty own_turns_to_recovery, "
                    f"got {turns_raw!r}"
                )
            if censored_reason == "none":
                errors.append(
                    f"Row {idx}: recovered='false' requires non-'none' censored_reason"
                )

    for sid, splits in sorted(session_splits.items()):
        if len(splits) > 1:
            errors.append(f"Split leakage: session_id {sid!r} appears in both dev and holdout")
    for gid, splits in sorted(game_splits.items()):
        if len(splits) > 1:
            errors.append(f"Split leakage: game_id {gid!r} appears in both dev and holdout")

    return LogValidationResult(
        valid=not errors,
        row_count=row_count,
        sha256=sha256,
        split_counts=dict(sorted(split_counts.items())),
        errors=tuple(errors),
        warnings=tuple(warnings),
    )


def validate_log_file(path: Path) -> LogValidationResult:
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    text = raw.decode("utf-8")
    reader = csv.DictReader(text.splitlines())
    return validate_log_rows(reader.fieldnames, reader, sha256=digest)


def load_log_observations(
    path: Path,
    *,
    split: str = "dev",
    horizon: int = DEFAULT_HORIZON,
    allow_holdout: bool = False,
) -> tuple[list[RecoveryObservation], LogValidationResult]:
    """Load validated observations, blocking holdout reads unless explicitly allowed."""
    if split not in {"dev", "holdout", "all"}:
        raise ValueError(f"Unsupported split selector: {split!r}")
    if split in {"holdout", "all"} and not allow_holdout:
        raise PermissionError(
            "Holdout evaluation rows are sealed; pass --allow-holdout only during "
            "frozen blind scoring."
        )
    validation = validate_log_file(path)
    if not validation.valid:
        raise ValueError("Invalid log file:\n" + "\n".join(validation.errors[:10]))

    observations: list[RecoveryObservation] = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            row_split = (row["split"] or "").strip()
            if split != "all" and row_split != split:
                continue
            established = row["pre_wipe_established"].strip() == "true"
            recovered = row["recovered"].strip() == "true"
            censored_reason = row["censored_reason"].strip()
            turns_to_recovery = int(row["own_turns_to_recovery"].strip()) if recovered else None
            if recovered and turns_to_recovery is not None:
                observed_turns = turns_to_recovery
            elif censored_reason == "horizon_reached":
                observed_turns = horizon
            else:
                # Without a dedicated censor-turn column in minimal logs, early stops exit after 0.
                observed_turns = 0
            observations.append(
                RecoveryObservation(
                    established=established,
                    recovered=recovered,
                    turns_to_recovery=turns_to_recovery,
                    observed_turns=observed_turns,
                    censored_reason=censored_reason,
                    archetype=row["archetype"].strip(),
                    wipe_type=row["wipe_type"].strip(),
                )
            )
    return observations, validation


def kaplan_meier_recovery(
    observations: Sequence[RecoveryObservation],
    *,
    checkpoints: Sequence[int] = DEFAULT_CHECKPOINTS,
) -> tuple[int | None, dict[int, CheckpointSummary]]:
    """Compute exact Kaplan-Meier cumulative recovery curve among established observations."""
    est = [o for o in observations if o.established]
    if not est:
        return None, {
            cp: CheckpointSummary(cp, 0, 0, None, None, None, None) for cp in checkpoints
        }

    max_cp = max(checkpoints) if checkpoints else 0
    max_obs = max(
        ((o.turns_to_recovery if o.recovered else o.observed_turns) or 0 for o in est),
        default=0,
    )
    max_t = max(max_cp, max_obs)

    survival = 1.0
    km_by_turn: dict[int, float] = {}
    at_risk_by_turn: dict[int, int] = {}
    events_by_turn: dict[int, int] = {}
    median: int | None = None

    for t in range(0, max_t + 1):
        at_risk = sum(
            1
            for o in est
            if (
                o.turns_to_recovery
                if o.recovered and o.turns_to_recovery is not None
                else o.observed_turns
            )
            >= t
        )
        events = sum(1 for o in est if o.recovered and o.turns_to_recovery == t)
        at_risk_by_turn[t] = at_risk
        events_by_turn[t] = events
        if at_risk > 0 and events > 0:
            survival *= 1.0 - (events / at_risk)
        km_val = round(1.0 - survival, 4)
        km_by_turn[t] = km_val
        if median is None and km_val >= 0.5:
            median = t

    summaries: dict[int, CheckpointSummary] = {}
    n_est = len(est)
    for cp in checkpoints:
        rec_by_cp = sum(
            1
            for o in est
            if o.recovered and o.turns_to_recovery is not None and o.turns_to_recovery <= cp
        )
        lo, hi = wilson_interval(rec_by_cp, n_est)
        summaries[cp] = CheckpointSummary(
            turn=cp,
            at_risk=at_risk_by_turn.get(cp, 0),
            events_at_turn=events_by_turn.get(cp, 0),
            km_recovery=km_by_turn.get(cp),
            raw_recovery_rate=round(rec_by_cp / n_est, 4),
            wilson_low=lo,
            wilson_high=hi,
        )
    return median, summaries


def summarize_recovery(
    observations: Sequence[RecoveryObservation],
    *,
    checkpoints: Sequence[int] = DEFAULT_CHECKPOINTS,
) -> RecoverySummary:
    n_total = len(observations)
    est = [o for o in observations if o.established]
    n_est = len(est)
    n_unest = n_total - n_est
    pct_unest = round(n_unest / n_total, 4) if n_total > 0 else None
    n_rec = sum(1 for o in est if o.recovered)
    n_cen = n_est - n_rec
    cen_reasons = Counter(o.censored_reason for o in est if not o.recovered)
    median, cp_map = kaplan_meier_recovery(est, checkpoints=checkpoints)
    return RecoverySummary(
        n_total=n_total,
        n_established=n_est,
        n_unestablished=n_unest,
        pct_unestablished=pct_unest,
        n_recovered=n_rec,
        n_censored=n_cen,
        censored_by_reason=dict(sorted(cen_reasons.items())),
        median_turns_to_recovery=median,
        checkpoints=tuple(cp_map[cp] for cp in checkpoints),
    )


def compute_paired_control_gap(
    control_active_by_turn: dict[int, float],
    wipe_recovery_by_turn: dict[int, float],
) -> dict[int, float]:
    """Difference (control - wipe) across shared post-wipe turn checkpoints."""
    shared = sorted(set(control_active_by_turn) & set(wipe_recovery_by_turn))
    return {
        k: round(control_active_by_turn[k] - wipe_recovery_by_turn[k], 4) for k in shared
    }


def score_predictions(
    predicted_by_turn: dict[int, float],
    observed_summary: RecoverySummary,
    *,
    predicted_median: float | None = None,
) -> dict[str, float | None]:
    """Evaluate predicted cumulative recovery rates against observed summary."""
    if observed_summary.n_established == 0:
        return {
            "mae_checkpoints": None,
            "rmse_checkpoints": None,
            "max_abs_error": None,
            "median_turn_error": None,
        }
    obs_map = {
        cp.turn: cp.km_recovery
        for cp in observed_summary.checkpoints
        if cp.km_recovery is not None
    }
    shared = sorted(set(predicted_by_turn) & set(obs_map))
    if not shared:
        return {
            "mae_checkpoints": None,
            "rmse_checkpoints": None,
            "max_abs_error": None,
            "median_turn_error": None,
        }
    diffs = [abs(predicted_by_turn[k] - obs_map[k]) for k in shared]
    sq_diffs = [(predicted_by_turn[k] - obs_map[k]) ** 2 for k in shared]
    med_err: float | None = None
    if predicted_median is not None and observed_summary.median_turns_to_recovery is not None:
        med_err = round(abs(predicted_median - observed_summary.median_turns_to_recovery), 4)
    return {
        "mae_checkpoints": round(sum(diffs) / len(diffs), 4),
        "rmse_checkpoints": round(math.sqrt(sum(sq_diffs) / len(sq_diffs)), 4),
        "max_abs_error": round(max(diffs), 4),
        "median_turn_error": med_err,
    }


def _load_fixture_deck(deck_stem: str):
    """Load an offline fixture deck cleanly using read-only engine helpers."""
    from app.api.samples import get_sample_card_catalog
    from app.importers.resolver import CardResolver
    from app.importers.text_parser import parse_decklist_text
    from app.lenses import evaluate_deck_with_lenses
    from app.simulator import from_resolved

    deck_path = Path(__file__).resolve().parents[1] / "decks" / f"{deck_stem}.txt"
    parsed = parse_decklist_text(deck_path.read_text(encoding="utf-8"))
    cmds, main, _, issues = CardResolver(get_sample_card_catalog()).resolve_deck(parsed)
    if issues:
        raise ValueError(f"Unresolved cards in fixture {deck_stem}: {issues}")
    evaluation = evaluate_deck_with_lenses(cmds, main)
    return from_resolved(cmds, main, evaluation)


def run_current_simulator_baseline(
    *,
    iterations: int = 400,
    seed: int = 61703,
    wipe_turn: int = 5,
    turns: int = 11,
) -> dict[str, Any]:
    """Run read-only paired no-wipe vs. creature-wipe probes on unmodified SequencedSimulator.

    Note: Current Pilot lacks REC-* thresholds, graveyard recursion, noncreature board wiping,
    and wipe protection. Results reflect proxy creature/commander metrics only.
    """
    from app.simulator import Config
    from app.simulator.sequencing import Pilot, SequencedSimulator, Stress

    if not 1 <= wipe_turn < turns:
        raise ValueError("wipe_turn must be inside 1..turns-1")

    cfg = Config(iterations=iterations, seed=seed, turns=turns)
    sim_ctrl = SequencedSimulator(Stress())
    sim_wipe = SequencedSimulator(Stress(wipes=(wipe_turn,)))

    decks_out: list[dict[str, Any]] = []
    for deck_stem, archetype, criterion_id in SAMPLE_DECK_ARCHETYPES:
        deck = _load_fixture_deck(deck_stem)
        rep_ctrl = sim_ctrl.simulate(deck, cfg)
        rep_wipe = sim_wipe.simulate(deck, cfg)

        rng = np.random.default_rng(seed)
        trial_seeds = rng.integers(0, 2**63 - 1, iterations)

        ctrl_obs: list[RecoveryObservation] = []
        wipe_obs: list[RecoveryObservation] = []
        recast_hits = 0
        est_count = 0
        post_wipe_mana_ctrl: list[int] = []
        post_wipe_mana_wipe: list[int] = []

        for tseed in trial_seeds:
            p_ctrl = Pilot(deck, np.random.default_rng(int(tseed)))
            p_wipe = Pilot(deck, np.random.default_rng(int(tseed)))

            def board_proxy(p: Pilot) -> bool:
                # Current Pilot only tracks creatures/commanders in p.board cleanly.
                non_ramp_creatures = sum(1 for c in p.board if c.creature and not c.ramp)
                cmd_in = any(c in p.board for c in p.commanders)
                return cmd_in or non_ramp_creatures >= 2

            est_at_w = False
            ctrl_rec_turn: int | None = None
            wipe_rec_turn: int | None = None
            pre_casts = 0
            recast_seen = False

            for t in range(1, turns + 1):
                m_c = p_ctrl.turn(t)
                m_w = p_wipe.turn(t)
                if t == wipe_turn + 1:
                    post_wipe_mana_ctrl.append(m_c)
                    post_wipe_mana_wipe.append(m_w)
                if t == wipe_turn:
                    est_at_w = board_proxy(p_wipe)
                    pre_casts = sum(p_wipe.casts.values())
                    p_wipe.disrupt(wipe=True)
                    if est_at_w and board_proxy(p_wipe):
                        wipe_rec_turn = 0
                    if est_at_w and board_proxy(p_ctrl):
                        ctrl_rec_turn = 0
                elif t > wipe_turn and est_at_w:
                    k = t - wipe_turn
                    if ctrl_rec_turn is None and board_proxy(p_ctrl):
                        ctrl_rec_turn = k
                    if wipe_rec_turn is None and board_proxy(p_wipe):
                        wipe_rec_turn = k
                    if not recast_seen and sum(p_wipe.casts.values()) > pre_casts:
                        recast_seen = True

            if est_at_w:
                est_count += 1
                if recast_seen:
                    recast_hits += 1

            obs_h = turns - wipe_turn
            ctrl_obs.append(
                RecoveryObservation(
                    established=est_at_w,
                    recovered=ctrl_rec_turn is not None,
                    turns_to_recovery=ctrl_rec_turn,
                    observed_turns=obs_h,
                    censored_reason="none" if ctrl_rec_turn is not None else "horizon_reached",
                )
            )
            wipe_obs.append(
                RecoveryObservation(
                    established=est_at_w,
                    recovered=wipe_rec_turn is not None,
                    turns_to_recovery=wipe_rec_turn,
                    observed_turns=obs_h,
                    censored_reason="none" if wipe_rec_turn is not None else "horizon_reached",
                )
            )

        sum_ctrl = summarize_recovery(ctrl_obs)
        sum_wipe = summarize_recovery(wipe_obs)
        ctrl_km = {
            cp.turn: cp.km_recovery for cp in sum_ctrl.checkpoints if cp.km_recovery is not None
        }
        wipe_km = {
            cp.turn: cp.km_recovery for cp in sum_wipe.checkpoints if cp.km_recovery is not None
        }

        decks_out.append(
            {
                "deck_id": deck_stem,
                "archetype": archetype,
                "recovery_criterion_id": criterion_id,
                "iterations": iterations,
                "seed": seed,
                "wipe_turn": wipe_turn,
                "established_before_wipe": est_count,
                "pct_unestablished": sum_wipe.pct_unestablished,
                "commander_recast_rate_among_established": round(recast_hits / est_count, 4)
                if est_count
                else None,
                "avg_mana_t6_control": round(
                    sum(post_wipe_mana_ctrl) / len(post_wipe_mana_ctrl), 2
                ),
                "avg_mana_t6_wipe": round(sum(post_wipe_mana_wipe) / len(post_wipe_mana_wipe), 2),
                "report_ctrl_commander_rate": round(rep_ctrl.commander_cast_rate, 4),
                "report_wipe_commander_rate": round(rep_wipe.commander_cast_rate, 4),
                "proxy_median_turns_control": sum_ctrl.median_turns_to_recovery,
                "proxy_median_turns_wipe": sum_wipe.median_turns_to_recovery,
                "proxy_km_control": ctrl_km,
                "proxy_km_wipe": wipe_km,
                "paired_control_gap": compute_paired_control_gap(ctrl_km, wipe_km),
                "unmeasured_in_current_sim": True,
                "limitations": [
                    (
                        "Creature/commander board proxy only; ignores noncreature engines, "
                        "graveyard recursion, and wipe protection"
                    ),
                    (
                        "Stress(wipes=(W,)) never wipes mana rocks/sources and deletes "
                        "creatures without graveyard zone"
                    ),
                ],
            }
        )

    return {
        "iterations": iterations,
        "seed": seed,
        "wipe_turn": wipe_turn,
        "turns": turns,
        "decks": decks_out,
    }


def _format_baseline_markdown(payload: dict[str, Any]) -> str:
    lines = [
        (
            f"# Current SequencedSimulator Baseline "
            f"(`iterations={payload['iterations']}`, `seed={payload['seed']}`, "
            f"`W={payload['wipe_turn']}`, `T_max={payload['turns']}`)"
        ),
        "",
        (
            "> **Proxy Only (`unmeasured_in_current_sim=true`):** Uses current "
            "creature/commander board proxy only; ignores noncreature engines, "
            "graveyard recursion, rock sweeps, and counter/indestructible protection."
        ),
        "",
        (
            "| Deck | Archetype | Established @ T5 | Unest. | Commander Recast "
            "| T6 Mana (Ctrl / Wipe) | Proxy Median (Ctrl / Wipe) "
            "| Proxy Wipe KM W+1 / W+2 / W+4 | Gap @ W+2 (Ctrl - Wipe) |"
        ),
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: |",
    ]
    for d in payload["decks"]:
        unest = (
            f"{d['pct_unestablished'] * 100:.1f}%"
            if d["pct_unestablished"] is not None
            else "n/a"
        )
        recast = (
            f"{d['commander_recast_rate_among_established'] * 100:.1f}%"
            if d["commander_recast_rate_among_established"] is not None
            else "n/a"
        )
        km = d["proxy_km_wipe"]
        km_str = f"{km.get(1, 0)*100:.1f}% / {km.get(2, 0)*100:.1f}% / {km.get(4, 0)*100:.1f}%"
        med = f"{d['proxy_median_turns_control']} / {d['proxy_median_turns_wipe']}"
        gap2 = f"{d['paired_control_gap'].get(2, 0.0)*100:+.1f}pp"
        lines.append(
            f"| `{d['deck_id']}` | `{d['archetype']}` "
            f"| {d['established_before_wipe']}/{d['iterations']} "
            f"| {unest} | {recast} | {d['avg_mana_t6_control']:.2f} / {d['avg_mana_t6_wipe']:.2f} "
            f"| {med} | {km_str} | {gap2} |"
        )
    return "\n".join(lines)


def _format_summary_markdown(summary: RecoverySummary, label: str) -> str:
    unest_pct = (
        f" ({summary.pct_unestablished * 100:.1f}%)"
        if summary.pct_unestablished is not None
        else ""
    )
    lines = [
        f"## Boardwipe Recovery Summary — {label}",
        (
            f"- Rows: total=`{summary.n_total}`, established=`{summary.n_established}`, "
            f"unestablished=`{summary.n_unestablished}`{unest_pct}"
        ),
        (
            f"- Outcomes among established: recovered=`{summary.n_recovered}`, "
            f"censored=`{summary.n_censored}` (`{summary.censored_by_reason}`)"
        ),
        f"- KM Median own turns to recovery: `{summary.median_turns_to_recovery}`",
        "",
        "| Post-Wipe Turn | At Risk | Recoveries | KM Recovery | Raw Rate (95% Wilson CI) |",
        "| ---: | ---: | ---: | ---: | --- |",
    ]
    for cp in summary.checkpoints:
        km = f"{cp.km_recovery * 100:.1f}%" if cp.km_recovery is not None else "n/a"
        if (
            cp.raw_recovery_rate is not None
            and cp.wilson_low is not None
            and cp.wilson_high is not None
        ):
            lo_pct = cp.wilson_low * 100
            hi_pct = cp.wilson_high * 100
            raw = f"{cp.raw_recovery_rate * 100:.1f}% ([{lo_pct:.1f}%, {hi_pct:.1f}%])"
        else:
            raw = "n/a"
        lines.append(f"| W+{cp.turn} | {cp.at_risk} | {cp.events_at_turn} | {km} | {raw} |")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate", help="Validate CSV schema, invariants, and split separation")
    p_val.add_argument("csv_path", type=Path)

    p_sum = sub.add_parser("summarize", help="Summarize recovery metrics from a validated CSV log")
    p_sum.add_argument("csv_path", type=Path)
    p_sum.add_argument("--split", choices=["dev", "holdout", "all"], default="dev")
    p_sum.add_argument("--allow-holdout", action="store_true")
    p_sum.add_argument("--json", action="store_true")

    p_base = sub.add_parser("baseline-sim", help="Run read-only baseline on SequencedSimulator")
    p_base.add_argument("--iterations", type=int, default=400)
    p_base.add_argument("--seed", type=int, default=61703)
    p_base.add_argument("--wipe-turn", type=int, default=5)
    p_base.add_argument("--turns", type=int, default=11)
    p_base.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)

    if args.command == "validate":
        res = validate_log_file(args.csv_path)
        print(
            f"Validation {'PASSED' if res.valid else 'FAILED'}: "
            f"rows={res.row_count} splits={res.split_counts} sha256={res.sha256[:12]}"
        )
        for w in res.warnings:
            print(f"WARNING: {w}")
        for e in res.errors:
            print(f"ERROR: {e}")
        return 0 if res.valid else 1

    if args.command == "summarize":
        try:
            obs, res = load_log_observations(
                args.csv_path, split=args.split, allow_holdout=args.allow_holdout
            )
        except (PermissionError, ValueError) as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        overall = summarize_recovery(obs)
        by_arch: dict[str, RecoverySummary] = {}
        for arch in sorted({o.archetype for o in obs if o.archetype}):
            by_arch[arch] = summarize_recovery([o for o in obs if o.archetype == arch])
        if args.json:
            print(
                json.dumps(
                    {
                        "split": args.split,
                        "sha256": res.sha256,
                        "overall": asdict(overall),
                        "by_archetype": {k: asdict(v) for k, v in by_arch.items()},
                    },
                    indent=2,
                )
            )
        else:
            print(_format_summary_markdown(overall, f"split={args.split}"))
            for arch, asum in by_arch.items():
                print()
                print(_format_summary_markdown(asum, f"archetype={arch}"))
        return 0

    payload = run_current_simulator_baseline(
        iterations=args.iterations,
        seed=args.seed,
        wipe_turn=args.wipe_turn,
        turns=args.turns,
    )
    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print(_format_baseline_markdown(payload))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

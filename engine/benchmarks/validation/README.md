# Independent Mechanics Validation Suite (`engine/benchmarks/validation/`)

Zero-network, independent validation harness evaluating MTGRanking's card understanding, structured AST parsing, rules legality, action resolution, and contextual synergy/anti-synergy modeling across **5 isolated evaluation levels (A–E)** and **15 mechanical categories**.

Expected behaviors are derived strictly from Scryfall Oracle wording and Magic: The Gathering Comprehensive Rules (CR) — never from parser heuristics.

---

## CLI Usage

Run from `engine/` using `.venv/bin/python`:

```sh
# Print full Level A-E and Category 1-15 metrics on the public dev suite
.venv/bin/python -m benchmarks.validation.runner --summary

# Verify zero regressions on passing tests and zero untracked FPs/FNs vs baseline.json
.venv/bin/python -m benchmarks.validation.runner --summary --check-baseline

# Run against an external / held-out corpus without modifying code
.venv/bin/python -m benchmarks.validation.runner --cases /path/to/holdout.json --summary

# Validate boardwipe game-log CSV schema/splits, summarize dev KM curves, or run baseline-sim
.venv/bin/python -m benchmarks.validation.boardwipe_eval validate ../docs/validation/boardwipe_recovery_log_template.csv
.venv/bin/python -m benchmarks.validation.boardwipe_eval summarize /path/to/boardwipe_logs_dev.csv --split dev
.venv/bin/python -m benchmarks.validation.boardwipe_eval baseline-sim --iterations 400 --seed 61703

# Check Stratified 50/50 Draw v2 disjointness and run offline dev diagnostics (N=60)
.venv/bin/python -m benchmarks.validation.draw_v2_eval --summary --check-disjoint
```

---

## Evaluation Levels (A–E)

1. **`A_oracle_interpretation`** — Signal extraction (`signals.extract_profile`), actor attribution, and inspector attributes (`attributes.py`).
2. **`B_structured_representation`** — Typed AST fidelity (`mechanics.describe`, `sacrifice.review_sacrifices`, `spells.compile_spell`), separating explicit parser abstentions (`unknown`/`unparsed`) from incorrect structures.
3. **`C_legal_action`** — Action legality checks (`mechanics_lab`, `spell_lab`, `Sacrifice.candidates`): tapping, summoning sickness, restricted mana, alternative sacrifices, sorcery equip timing, and multi-step mana payment order.
4. **`D_effect_resolution`** — Post-action state accuracy: pool conservation, `next_turn` cleanup, zero-toughness SBAs vs sacrifices, attachment tracking, replacement effects, and LIFO spell/trigger resolution.
5. **`E_contextual_interaction`** — Card-pair synergy and conflict checks (`strategy.graph`): low-keyword-overlap genuine interactions, cast-vs-land distinctions, downside traps, and explicit anti-synergy detection.

Success at one level never assumes success at another. False positives emitted on unimplemented mechanics are always counted as **`FP`**, never hidden under `UNSUPPORTED`.

---

## CI Monotonic Regression Policy (`baseline.json`)

[`engine/tests/test_mechanics_validation.py`](../../tests/test_mechanics_validation.py) verifies:
- `must_pass_ids` in [`baseline.json`](baseline.json) stay `TP` or `TN` (zero regressions).
- Every `FP` and `FN` is tracked under `allowed_non_pass`, `FP <= max_fp_total`, and no case escalates into `FP`.
- Missing/unsupported mechanics (`UNSUPPORTED`, tracked `known_bug`/`known_limitation`) **never break CI**. When a Codex fix converts an `allowed_non_pass` case into `TP`/`TN`, tests stay green automatically until `baseline.json` is promoted.

---

## Baseline Benchmark Summary (`cb685dd`, Public Dev Corpus `N = 274`)

- **Untouched `N = 244` Suite Progression (`a075093` → `cb685dd`, PRs #45–#52):** `TP: 71 → 88`, `FP: 21 → 2`, `TN: 72 → 91`, `FN: 36 → 27`, `ABSTAIN: 23 → 16`, `UNSUPPORTED: 21 → 20` (`0` regressions).
- **`8c667a0` → `cb685dd` Progression (`N = 258`, PR #52 + PR #53):** All `258` prior cases remain regression-free (`TP=94`, `FP=4`, `TN=95`, `FN=29`, `ABSTAIN=16 (+13/-3)`, `UNSUPPORTED=20`); PR #52's linked-payoff discard logic verifies cleanly across the expanded cases below.
- **Expanded `N = 274` Overall (`cb685dd`, incl. `16` new discard-in-context & boardwipe-staple cases `LA-066..074`, `LE-057..063`):** `TP=99`, `FP=4`, `TN=102`, `FN=33`, `ABSTAIN=16 (+13/-3)`, `UNSUPPORTED=20` | **Precision:** `96.1%` | **Strict Recall:** `68.3%` | **Supported Recall:** `75.0%` | **Attempted Coverage:** `86.9%` | **Attempted Accuracy:** `84.5%`
- **By Level (`N = 274`):**
  - `A_oracle_interpretation` (`N=74`): `TP=22, FP=1, TN=31, FN=19, ABSTAIN=1` (`Prec=95.7%`, `Strict Rec=52.4%`, `Cov=98.7%`, `Acc=72.6%`)
  - `B_structured_representation` (`N=49`): `TP=23, FP=0, TN=18, FN=0, ABSTAIN=8` (`Prec=100.0%`, `Strict Rec=74.2%`, `Cov=83.7%`, `Acc=100.0%`)
  - `C_legal_action` (`N=47`): `TP=17, FP=0, TN=26, FN=2, ABSTAIN=1, UNSUP=1` (`Prec=100.0%`, `Strict Rec=89.5%`, `Cov=95.7%`, `Acc=95.6%`)
  - `D_effect_resolution` (`N=41`): `TP=30, FP=0, TN=5, FN=0, ABSTAIN=6` (`Prec=100.0%`, `Strict Rec=88.2%`, `Cov=85.4%`, `Acc=100.0%`)
  - `E_contextual_interaction` (`N=63`): `TP=7, FP=3, TN=22, FN=12, UNSUP=19` (`Prec=70.0%`, `Strict Rec=36.8%`, `Cov=69.8%`, `Acc=65.9%`)

---

## Private Held-Out Suite Commitment (`v1`, Outside Git)

- **Location:** Kept private outside Git (zero primary card overlap with `cases/`).
- **Size & Structure:** `N = 45` cases (`3` per category across all 15 categories; level distribution: `22 A`, `7 B`, `5 C`, `2 D`, `9 E`).
- **SHA-256 Pre-Registration Digest:** `36ba3ef55bcff0187b63e48620d897981f5dfcd506b407f60790e4e7f004161e`
- **Usage Policy:** Held-out cards and individual answers remain undisclosed until Codex freezes a candidate parser/mechanics release for blind checkpoint evaluation.

---

## Stratified `50/50` Draw Evaluation Benchmark (`v2`)

- **Purpose:** Replaces PR #32 v1's `90:10` positive skew (permanently frozen in [`BLIND_DRAW_V1_RESULTS.md`](../../../docs/validation/BLIND_DRAW_V1_RESULTS.md)) with `12` balanced strata (`6` positive, `6` negative), `5` dev + `5` blind each. Full report: [`DRAW_V2_BENCHMARK.md`](../../../docs/validation/DRAW_V2_BENCHMARK.md).
- **Public Dev Corpus:** [`draw_v2_dev.json`](draw_v2_dev.json) (`N = 60`, `30 true / 30 false`, SHA-256 `497a462bfa1d813b08afed689d10a27682654beb4d5fee86f3796aa2abf81a8b`).
  - `main` (`3a715eb`) diagnostics: `baseline` `78.3%` Acc (`TP=17, FP=0, TN=30, FN=13`, `Prec=100.0%`), `grammar` `61.7%` Acc / `97.4%` AttAcc (`TP=20, FP=0, TN=17, FN=1, Abst=22`, `Prec=100.0%`), `ml` `61.7%` Acc (`13` FPs), `hybrid` `80.0%` Acc (`7` FPs).
- **Sealed Blind Manifest:** [`draw_v2_blind_manifest.csv`](draw_v2_blind_manifest.csv) (`N = 60`, blank `label`/`notes`, SHA-256 `0bcbd862d2a08647eb2bffca2ca34c80113d20edbf7c5a96d333ca0148202678`; private Reviewer 1 answers outside Git: `8e1eb36cf0213e44267e84d65c45921eafdd454bb7d051ba4988d25cd3afa238`).
- **Integrity Gate:** [`test_draw_v2_validation.py`](../../tests/test_draw_v2_validation.py) enforces `50/50` stratum parity, blank blind fields, and zero overlap with v1 dev, v1 blind, and `mechanics_audit.json`.

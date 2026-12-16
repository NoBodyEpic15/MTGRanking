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

## Baseline Benchmark Summary (`8c667a0`, Public Dev Corpus `N = 258`)

- **Untouched `N = 244` Suite Progression (`a075093` → `8c667a0`, PRs #45–#51):** `TP: 71 → 88`, `FP: 21 → 2`, `TN: 72 → 91`, `FN: 36 → 27`, `ABSTAIN: 23 → 16`, `UNSUPPORTED: 21 → 20` (**Precision:** `77.2% → 97.8%`, **Strict Recall:** `55.9% → 68.8%`, **Attempted Accuracy:** `71.5% → 86.1%`, `0` regressions — `36` previously failing/abstained cases promoted to `TP`/`TN`).
- **Expanded `N = 258` Overall (`8c667a0`, incl. `LA-051` + `LC-032` fixture fixes & `14` new PR #48/#50/#51 cases):** `TP=94`, `FP=4`, `TN=95`, `FN=29`, `ABSTAIN=16 (+13/-3)`, `UNSUPPORTED=20` | **Precision:** `95.9%` | **Strict Recall:** `69.1%` | **Supported Recall:** `76.4%` | **Attempted Coverage:** `86.1%` | **Attempted Accuracy:** `85.1%`
- **By Level (`N = 258`):**
  - `A_oracle_interpretation` (`N=65`): `TP=20, FP=1, TN=27, FN=16, ABSTAIN=1` (`Prec=95.2%`, `Cov=98.5%`, `Acc=73.4%`)
  - `B_structured_representation` (`N=49`): `TP=23, FP=0, TN=18, FN=0, ABSTAIN=8` (`Prec=100.0%`, `Cov=83.7%`, `Acc=100.0%`)
  - `C_legal_action` (`N=47`): `TP=17, FP=0, TN=26, FN=2, ABSTAIN=1, UNSUP=1` (`Prec=100.0%`, `Cov=95.7%`, `Acc=95.6%`)
  - `D_effect_resolution` (`N=41`): `TP=30, FP=0, TN=5, FN=0, ABSTAIN=6` (`Prec=100.0%`, `Cov=85.4%`, `Acc=100.0%`)
  - `E_contextual_interaction` (`N=56`): `TP=4, FP=3, TN=19, FN=11, UNSUP=19` (`Prec=57.1%`, `Cov=66.1%`, `Acc=62.2%`)

---

## Private Held-Out Suite Commitment (`v1`, Outside Git)

- **Location:** Kept private outside Git (zero primary card overlap with `cases/`).
- **Size & Structure:** `N = 45` cases (`3` per category across all 15 categories; level distribution: `22 A`, `7 B`, `5 C`, `2 D`, `9 E`).
- **SHA-256 Pre-Registration Digest:** `36ba3ef55bcff0187b63e48620d897981f5dfcd506b407f60790e4e7f004161e`
- **Usage Policy:** Held-out cards and individual answers remain undisclosed until Codex freezes a candidate parser/mechanics release for blind checkpoint evaluation.

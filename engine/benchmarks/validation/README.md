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

## Baseline Benchmark Summary (`38caacd`, Public Dev Corpus `N = 204`)

- **Overall:** `TP=57`, `FP=24`, `TN=48`, `FN=32`, `ABSTAIN=22 (+19/-3)`, `UNSUPPORTED=21` | **Precision:** `70.4%` | **Strict Recall:** `52.8%` | **Supported Recall:** `64.0%` | **Attempted Coverage:** `78.9%` | **Attempted Accuracy:** `65.2%`
- **By Level:**
  - `A_oracle_interpretation` (`N=55`): `TP=13, FP=13, TN=10, FN=18, ABSTAIN=1` (`Prec=50.0%`, `Acc=42.6%`)
  - `B_structured_representation` (`N=36`): `TP=13, FP=1, TN=10, FN=0, ABSTAIN=12` (`Prec=92.9%`, `Acc=95.8%`)
  - `C_legal_action` (`N=35`): `TP=8, FP=2, TN=17, FN=3, ABSTAIN=3, UNSUP=2` (`Prec=80.0%`, `Acc=83.3%`)
  - `D_effect_resolution` (`N=30`): `TP=21, FP=0, TN=2, FN=1, ABSTAIN=6` (`Prec=100.0%`, `Acc=95.8%`)
  - `E_contextual_interaction` (`N=48`): `TP=2, FP=8, TN=9, FN=10, UNSUP=19` (`Prec=20.0%`, `Acc=37.9%`)

---

## Private Held-Out Suite Commitment (`v1`, Outside Git)

- **Location:** Kept private outside Git (zero primary card overlap with `cases/`).
- **Size & Structure:** `N = 45` cases (`3` per category across all 15 categories; level distribution: `22 A`, `7 B`, `5 C`, `2 D`, `9 E`).
- **SHA-256 Pre-Registration Digest:** `36ba3ef55bcff0187b63e48620d897981f5dfcd506b407f60790e4e7f004161e`
- **Usage Policy:** Held-out cards and individual answers remain undisclosed until Codex freezes a candidate parser/mechanics release for blind checkpoint evaluation.

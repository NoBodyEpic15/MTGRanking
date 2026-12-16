# Blind Draw Evaluation Status (`feat/card-understanding-benchmark` · v1)

- **Reviewed Benchmark Branch & Frozen Commit:** `feat/card-understanding-benchmark` @ `ecb1ec620ddad2a3aa62393d8f1cdefa181be1c9` (PR #32, Draft)
- **Baseline Code Commit:** `main` @ `ca2e2b6900a62cfdbcf6588e6ffcfcb4fd2dac80`
- **Pinned Oracle Snapshot Reference:** `mechanics_audit.json` SHA-256 `181fcaf0969f9d4c8035e4c0b02a5715e567b0f37484d0d9d587c76833a1420f`
- **Sample Size:** `N = 100` cards (`engine/benchmarks/draw_review.csv`)
- **Validation Status:** **Single-Review Complete · Joint Adjudication & Scoring Deferred**

---

## 1. Blinding & Integrity Attestation

In accordance with [`ANTIGRAVITY_DRAW.md`](https://github.com/NoBodyEpic15/MTGRanking/blob/ecb1ec620ddad2a3aa62393d8f1cdefa181be1c9/docs/validation/ANTIGRAVITY_DRAW.md):

1. **Zero Prediction / Model Inspection:** Reviewer 1 (Antigravity) has **not** opened, executed, or inspected any benchmark prediction, method, development set, or result files (`draw_results.json`, `draw_methods.py`, `draw_study.py`, `DRAW_STUDY.md`, `draw_development.json`, `test_draw_study.py`).
2. **Independent Scryfall Verification (`100 / 100` Exact Match):** Because the December 14 bulk `.jsonl.gz` dump is kept outside the environment and out of Git, all `100` manifest entries in `draw_review.csv` (`ecb1ec62`) were resolved via Scryfall `oracle_id` lookup, normalized to front-face text (`split("//")[0].strip()`), and verified against `front_sha256`:
   - Resolved cards: **100 / 100** (`0` missing)
   - `front_sha256` matches: **100 / 100** (`0` mismatches)
3. **Zero Individual Label Leakage in Git:** Individual answers and raw Oracle text are stored strictly in Reviewer 1's local scratch workspace (excluded from Git) so a second human reviewer remains 100% blind.
4. **Cryptographic Pre-Registration Commitment (Reviewer 1 CSV):**
   - Local artifact: `draw_review_reviewer1_ecb1ec62.csv` (100 rows, original `id`, `name`, `front_sha256` order preserved)
   - SHA-256: `844af6616ad38c2899a97ad5935e785dca77cca721e80da01408bd6fa04bc62b`

---

## 2. Single-Review Aggregate Summary (Pre-Adjudication)

| Category | Count | Share (`N = 100`) | Handling |
| --- | ---: | ---: | --- |
| `true` (front directly causes controller draw in >=1 legal situation) | 87 | 87.0% | Locked in private Reviewer 1 CSV |
| `false` (excluded: replacement-only, trigger condition only, separate Clue object, Saga reminder/impulse) | 10 | 10.0% | Locked in private Reviewer 1 CSV |
| Unlabeled Ambiguous (`label = ""`) | 3 | 3.0% | Deferred to joint adjudication per protocol step #4 |

Because PR #32 requires two blind human reviewers before adjudicating ambiguities and running `--score`, **scoring has intentionally not been executed**.

---

## 3. Neutral Rubric Clarification Questions for Joint Adjudication

The following boundary questions surfaced during Reviewer 1's pass and should be resolved jointly with Reviewer 2 before unsealing predictions (phrased cleanly without disclosing individual card answers):

1. **Opponent-Only Activation Agency:**
   - *Question:* When a front-face activated ability explicitly resolves by instructing the permanent's controller to draw cards, **but** carries `"Only your opponents may activate this ability"`, does that count as `true` (*any legal situation*, because an opponent can legally activate it) or `false` (*controller cannot initiate or reliably trigger the draw*)?
2. **Quoted Abilities Granted by Equipment / Auras to Existing Permanents:**
   - *Question:* The v1 brief excludes abilities belonging to *separate generated objects such as Clues*. Does that exclusion also apply when an Aura or Equipment grants a quoted ability (`"...has \"Whenever [it] deals combat damage to a player, draw a card\""` or `"{cost}: Draw a card"`) to an existing creature, vs. unquoted controller triggers watching an equipped/enchanted creature or unquoted group keyword grants (cf. PR #30 *The Wind Crystal*)?
3. **Class Imbalance & Adversarial Subclass Coverage (v2 Benchmark Recommendation):**
   - *Observation:* Even accounting for the 3 undecided rows, ~87% of the 100-card v1 manifest is positive (`true`). Negative edge cases explicitly named in the rubric—especially **opponent-only draws**, **draw restrictions** (*Narset*-style / `"can't draw"` effects), and **pure draw replacement multipliers** (*Teferi's Ageless Insight*-style effects)—have thin or zero coverage alongside Clue generators and draw-trigger conditions.
   - *Recommendation:* Do **not** tune on or modify this 100-card v1 sample after scoring. Instead, add a fresh **stratified v2 evaluation set** explicitly balancing opponent-only draws, restrictions, replacement effects, Clue/Blood tokens, and non-keyword alternate phrasings so we can compare `accuracy`, `missed cases` (FN), `false positives` (FP), and `abstentions` reliably.

---

## 4. Handoff Protocol for Reviewer 2 & Final Scoring

1. **Reviewer 2 Labeling (Independent & Blind):**
   - Copy `engine/benchmarks/draw_review.csv` (`ecb1ec62`) locally without inspecting Reviewer 1's scratch CSV or any PR #32 model predictions.
   - Verify Oracle text hashes against the pinned December 14 snapshot (or Scryfall `oracle_id` parity as above), label `true` / `false` (leaving genuinely uncertain cards blank with notes), and keep the file private outside Git.
2. **Adjudication & Agreement Recording:**
   - Compare Reviewer 1 (`844af661...`) vs. Reviewer 2 labels to record **pre-adjudication agreement** (`raw %` and Cohen's $\kappa$).
   - Jointly adjudicate disagreements and the 3 ambiguous boundary rows using cited Oracle rules text, then freeze the reconciled `answers.csv`.
3. **Single-Shot Benchmark Scoring (After Freeze):**
   - Check out PR #32's frozen commit (`ecb1ec62`) with the pinned December 14 `.jsonl.gz` Oracle dump and run:
     ```sh
     python -m benchmarks.draw_study oracle.jsonl.gz --score answers.csv
     ```
   - Compare deterministic rules, offline ML, and hybrid modes across **accuracy, missed positives (FN), false positives (FP), and abstention rates** before choosing an architecture or tuning any rules.

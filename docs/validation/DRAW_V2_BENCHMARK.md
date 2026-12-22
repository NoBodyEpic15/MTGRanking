# Stratified `50/50` Draw Evaluation Benchmark v2

- **Baseline Commit:** `3a715eb` (`main` after PR #58)
- **Prepared By:** Antigravity (Independent Validation)
- **Scope:** Public diagnostic dev corpus (`N = 60`, `30 true / 30 false`) + sealed blank blind manifest (`N = 60`, `30 true / 30 false`) + offline evaluator [`draw_v2_eval.py`](../../engine/benchmarks/validation/draw_v2_eval.py)
- **Status:** Public dev baseline recorded; blind v2 pre-registered for Reviewer 2 and **unscored** pending Codex's next frozen parser release.

---

## 1. Rationale & Relationship to PR #32 Blind Draw v1

PR #32 Blind Draw v1 ([`BLIND_DRAW_V1_RESULTS.md`](BLIND_DRAW_V1_RESULTS.md), permanently frozen at `77c377c8...`) showed an imbalanced `90 true / 10 false` class distribution and forbade tuning against v1 answers. Because only 10 negatives existed in v1, Specificity and False Positive Rate had wide variance, while Naive Bayes (`DrawNB`) looked artificially less damaging on recall-skewed accuracy than it actually is.

**Stratified Draw v2** fixes this class skew without touching or tuning on PR #32 v1:
- **Exact `50/50` balance:** `12` orthogonal strata (`6` positive + `6` negative), `10` unique Commander-legal cards per stratum, deterministically split `5` dev + `5` blind via `sha256("draw-v2-split:" + oracle_id)`.
- **Identical rubric:** *Can the front face (`oracle_text.split("//")[0].strip()`) directly cause its controller to draw at least one card in any legal situation?* Includes self-targeting, symmetric, optional, conditional, and direct keyword draws (`Cycling`, `Connive`, `Blitz`). Excludes opponent-only draws, draw-triggered reactions/punishers without draw effects, restrictions, replacement-only effects, pure typecycling, impulse/put-into-hand effects, back-face-only draws, and abilities belonging to separate generated tokens (Clue/Blood).
- **Zero classifier inspection on blind v2:** No parser (`baseline`, `grammar`, `ml`, or `hybrid`) has been run against the `60` blind cards or private Reviewer 1 labels.

---

## 2. 12-Stratum Taxonomy (`5` Dev + `5` Blind Each)

| Stratum | Label | Focus |
| --- | :---: | --- |
| `pos_direct_unconditional` | `true` | Direct unconditional draw spells or ETB draws for controller |
| `pos_modal_and_saga` | `true` | Modal spells (`•` bullets / Spree) with a draw mode, or Sagas with a draw chapter |
| `pos_multi_clause_conditional` | `true` | Multi-comma intervening-if triggers or `"For each ..., draw"` effects |
| `pos_symmetric_and_targeted` | `true` | Symmetric `"each player draws"` or extra draw on each player's draw step |
| `pos_keyword_draw` | `true` | Direct front-face draw keywords: plain `Cycling`, `Connive`, `Blitz` |
| `pos_costed_activated_or_alt_draw` | `true` | Costed activated abilities requiring mana, life, tap, sacrifice, or counters |
| `neg_opponent_only_draw` | `false` | Front face causes only opponent(s) to draw, never the controller |
| `neg_draw_punish_and_reaction` | `false` | Mentions `"draws a card"` only as a trigger condition; effect does not draw |
| `neg_draw_restriction_and_replacement` | `false` | Pure draw restrictions (`can't draw`, `skip your draw step`) or replacement-only (`would draw ... instead`, `Dredge`) |
| `neg_generated_token_draw` | `false` | Creates Clue (`Investigate`) or Blood tokens whose draw belongs to a separate object |
| `neg_hand_put_impulse_or_backface` | `false` | Look/put-into-hand, impulse exile, pure typecycling, or split/MDFC back-face-only draws |
| `neg_draw_step_or_non_draw_text` | `false` | Lexical `"draw"`, `"draw step"`, `"drawn"`, or `"game is a draw"` traps with zero card draw |

---

## 3. Zero-Overlap & Leakage Attestation

All `120` cards (`60` dev + `60` blind) were audited line-by-line against printed front-face Scryfall Oracle text and verified to have:
- `0` internal duplicates across `id`, `oracle_id`, lowercase `name`, `front_sha256`, and `draw_study.fingerprint(front_text)`.
- `0` dev↔blind overlaps.
- `0` overlaps with `engine/benchmarks/draw_development.json` (`76` cards), `engine/benchmarks/draw_review.csv` (`100` cards), `engine/benchmarks/mechanics_audit.json` (`31` challenges + `60` reviewed), or the private `N = 45` mechanics holdout (`36ba3ef5...`, checked strictly in-memory without exposing card names).
- Offline verification confirmed by `python -m benchmarks.validation.draw_v2_eval --check-disjoint` (`dev=60, blind=60, 0 internal or v1/audit overlaps`) and [`test_draw_v2_validation.py`](../../engine/tests/test_draw_v2_validation.py).

---

## 4. Blind v2 Pre-Registration & Reviewer 2 Workflow

| Artifact | Location | SHA-256 Digest | Visibility |
| --- | --- | --- | --- |
| Public dev diagnostic corpus (`N = 60`) | [`draw_v2_dev.json`](../../engine/benchmarks/validation/draw_v2_dev.json) | `497a462bfa1d813b08afed689d10a27682654beb4d5fee86f3796aa2abf81a8b` | Committed in Git |
| Blank blind review manifest (`N = 60`) | [`draw_v2_blind_manifest.csv`](../../engine/benchmarks/validation/draw_v2_blind_manifest.csv) | `0bcbd862d2a08647eb2bffca2ca34c80113d20edbf7c5a96d333ca0148202678` | Committed in Git (`label` & `notes` blank; no stratum or Oracle text) |
| Reviewer 1 blind answers (`N = 60`) | Outside Git (`scratch/draw_v2_blind_reviewer1.csv`, `chmod 444`) | `8e1eb36cf0213e44267e84d65c45921eafdd454bb7d051ba4988d25cd3afa238` | Private / sealed |

### Reviewer 2 Protocol
1. Label all `60` rows in a copy of [`draw_v2_blind_manifest.csv`](../../engine/benchmarks/validation/draw_v2_blind_manifest.csv) (`true` or `false` + brief notes for edge cases) using front-face Oracle text only, without reading Reviewer 1 answers or running MTGRanking classifiers.
2. Adjudicate any disagreements against the PR #32 / v2 rubric and freeze `answers_v2.csv` (record its SHA-256 outside Git).
3. Run one-shot blind scoring only after Codex freezes the candidate parser release.

---

## 5. `main` (`3a715eb`) Diagnostic Baseline on `draw_v2_dev.json` (`N = 60`)

Evaluated via `python -m benchmarks.validation.draw_v2_eval --summary --check-disjoint --dev-cache <pr32_cards_cache.json>` (`ml` and `hybrid` use `DrawNB` trained strictly on the `76` frozen PR #32 dev cards from `draw_development.json`):

| Method | TP | FP | TN | FN | Abst (+ / -) | Prec | Rec | Spec | BalAcc | F1 | Cov | AttAcc | Acc |
| --- | ---: | ---: | ---: | ---: | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline` | 17 | 0 | 30 | 13 | 0 (0/0) | 100.0% | 56.7% | 100.0% | 78.3% | 72.3% | 100.0% | 78.3% | 78.3% |
| `grammar` | 20 | 0 | 17 | 1 | 22 (9/13) | 100.0% | 66.7% | 56.7% | 61.7% | 80.0% | 63.3% | 97.4% | 61.7% |
| `ml` | 20 | 13 | 17 | 10 | 0 (0/0) | 60.6% | 66.7% | 56.7% | 61.7% | 63.5% | 100.0% | 61.7% | 61.7% |
| `hybrid` | 25 | 7 | 23 | 5 | 0 (0/0) | 78.1% | 83.3% | 76.7% | 80.0% | 80.6% | 100.0% | 80.0% | 80.0% |

### Per-Stratum Breakdown (`Correct / Total`, abstentions in parentheses)

| Stratum | `baseline` | `grammar` | `ml` | `hybrid` |
| --- | ---: | ---: | ---: | ---: |
| `pos_direct_unconditional` | 5/5 (ab=0) | 3/5 (ab=2) | 4/5 (ab=0) | 4/5 (ab=0) |
| `pos_modal_and_saga` | 0/5 (ab=0) | 3/5 (ab=2) | 5/5 (ab=0) | 5/5 (ab=0) |
| `pos_multi_clause_conditional` | 4/5 (ab=0) | 5/5 (ab=0) | 3/5 (ab=0) | 5/5 (ab=0) |
| `pos_symmetric_and_targeted` | 1/5 (ab=0) | 4/5 (ab=1) | 4/5 (ab=0) | 5/5 (ab=0) |
| `pos_keyword_draw` | 2/5 (ab=0) | 0/5 (ab=4) | 2/5 (ab=0) | 1/5 (ab=0) |
| `pos_costed_activated_or_alt_draw` | 5/5 (ab=0) | 5/5 (ab=0) | 2/5 (ab=0) | 5/5 (ab=0) |
| `neg_opponent_only_draw` | 5/5 (ab=0) | 2/5 (ab=3) | 0/5 (ab=0) | 2/5 (ab=0) |
| `neg_draw_punish_and_reaction` | 5/5 (ab=0) | 0/5 (ab=5) | 5/5 (ab=0) | 5/5 (ab=0) |
| `neg_draw_restriction_and_replacement` | 5/5 (ab=0) | 3/5 (ab=2) | 3/5 (ab=0) | 3/5 (ab=0) |
| `neg_generated_token_draw` | 5/5 (ab=0) | 5/5 (ab=0) | 5/5 (ab=0) | 5/5 (ab=0) |
| `neg_hand_put_impulse_or_backface` | 5/5 (ab=0) | 5/5 (ab=0) | 2/5 (ab=0) | 5/5 (ab=0) |
| `neg_draw_step_or_non_draw_text` | 5/5 (ab=0) | 2/5 (ab=3) | 2/5 (ab=0) | 3/5 (ab=0) |

### Key Diagnostic Findings for Codex

1. **`DrawNB` fallback fails dramatically under balanced `50/50` negatives:**
   - `baseline` and `grammar` both maintain **`0` FPs (`100.0%` Precision)**.
   - Falling back from `grammar` to `DrawNB` (`hybrid`) injects **`7` FPs** (`Precision: 100.0% → 78.1%`, `Specificity` drops from `100.0%` vs `baseline` to `76.7%`) across *Shah of Naar Isle*, *Kuroki, Thief of Talents*, *Phelddagrif*, *Omen Machine*, *Solitary Confinement*, *Armageddon Clock*, and *Taigam, Sidisi's Hand*. Standalone `ml` scores `0/5` on `neg_opponent_only_draw` (`13` FPs total).
2. **Concrete deterministic `baseline` (`signals.extract_profile`) FN patterns (`13` FNs):**
   - **Modal bullets & Sagas (`0/5`):** *Abzan Charm*, *Cryptic Command*, *Archmage's Charm*, *Scroll of Isildur*, *The Bath Song*.
   - **Symmetric & draw-step phrasing (`1/5`):** *Minds Aglow*, *Loran of the Third Path*, *Rites of Flourishing*, *Anvil of Bogardan*.
   - **Keywords (`2/5`):** *Raffine, Scheming Seer*, *Ledger Shredder* (Connive), *Jaxis, the Troublemaker* (Blitz + granted dies-draw trigger).
   - **Multi-comma intervening-if (`4/5`):** *Guardian Project*.
3. **Deterministic `grammar` misses & abstentions (`22` abstentions, `1` FN, `97.4%` attempted accuracy):**
   - `FN` on *Jaxis, the Troublemaker*: `clean()` strips both `(...)` Blitz reminder text and `"..."` quoted granted trigger text before parsing.
   - Abstains on all `5/5` draw-reaction triggers (`neg_draw_punish_and_reaction`), `4/5` keyword draws (*Forgotten Cave*, *Akroma's Vengeance*, *Raffine*, *Ledger Shredder*), *Inspiring Overseer*, *Cloudblazer*, *Scroll of Isildur*, *The Bath Song*, and *Loran of the Third Path*.
4. **Complementary union without ML:**
   - Combining `baseline` + `grammar` deterministically (no `DrawNB` fallback) recovers **`24/30` positives (`80.0%` recall) with `0` FPs (`100.0%` precision)**; only *Scroll of Isildur*, *The Bath Song*, *Loran of the Third Path*, *Raffine, Scheming Seer*, *Ledger Shredder*, and *Jaxis, the Troublemaker* are missed by both — all straightforward syntactic/keyword rules.

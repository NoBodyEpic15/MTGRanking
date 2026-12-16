# Real-Game Logging Protocol — Boardwipe Recovery Validation

- **Empty Template:** [`boardwipe_recovery_log_template.csv`](boardwipe_recovery_log_template.csv) (keep committed template header-only with zero example rows).
- **Linked Experiment Design:** [`BOARDWIPE_RECOVERY_EXPERIMENT.md`](BOARDWIPE_RECOVERY_EXPERIMENT.md) (`REC-*` criteria and paired no-wipe simulator design).
- **Purpose:** Collect minimal, unambiguous real Commander table records to test simulator wipe-recovery predictions *post-hoc* without overfitting.

---

## 1. When to Log a Row

1. Track **one focal player/deck per game** (`game_id`).
2. Create one row each time a spell or ability resolves (or is prevented by that player's protection/counterspell) that threatens to remove **all or most creatures or nonland permanents** affecting the tracked player's board (`wipe_event_num = 1, 2, ...`).
3. Measure `wipe_turn_self` using the tracked player's **own completed turn count**:
   - If the tracked player finishes turn `5` and opponent Seat 3 casts *Wrath of God* before Seat 1's turn `6`, `wipe_turn_self = 5`, so turn `6` is **`own_turns_to_recovery = 1`**.
   - If the tracked player casts the wipe on their own turn `5`, `wipe_turn_self = 5` and turn `5` post-wipe main phase counts as `0` if `REC-*` already holds at end of turn `5`, otherwise turn `6` is `1`.
4. **Back-to-back wipes:** If a second boardwipe resolves *before* the tracked player recovers from wipe #1, mark wipe #1 as `recovered = false`, `own_turns_to_recovery = ""`, `censored_reason = wipe_cascade`, and start a new row (`wipe_event_num = 2`) for the second wipe.

---

## 2. Minimal Field Dictionary (`25` Columns)

| Column | Type / Allowed Values | Why Needed to Test Predictions |
| --- | --- | --- |
| `game_id` | String (`G-YYYYMMDD-NN`) | Unique game identifier; groups multiple wipes in one game. |
| `session_id` | String (`S-YYYYMMDD-XX`) | Playgroup/evening ID used for cluster-level `dev` / `holdout` assignment. |
| `split` | `dev` \| `holdout` | Enforces blind train/eval separation (see §4). |
| `deck_id` | String (e.g. `precon_simic_hakbal`) | Joins logged game to exact analyzed decklist / snapshot. |
| `deck_version` | String (e.g. `v1.2`, commit or snapshot tag) | Prevents testing predictions from an edited list against older games. |
| `commander_name` | Exact front-face name(s) | Maps commander(s) + commander lens context. |
| `archetype` | `creature_gowide` \| `polymorph_cheat` \| `noncreature_engine` \| `big_mana_ramp` \| `graveyard_recursion` | Stratifies evaluation across the 5 experiment buckets. |
| `pod_bracket` | `1` \| `2` \| `3` \| `4` \| `5` | Captures table speed & interaction tier (`Effective Play Bracket`). |
| `seat_order` | `1` \| `2` \| `3` \| `4` | Records seating order without mixing pod positions into one number. |
| `wipe_event_num` | Integer (`1, 2, ...`) | Distinguishes first wipe from cascade wipes in the same game. |
| `wipe_turn_self` | Integer (`>= 1`) | Own turn count of tracked player at wipe timing (`W`). |
| `wipe_type` | `creature_destroy` \| `creature_exile` \| `creature_damage_neg` \| `nonland_wipe` \| `artifact_enchant_wipe` \| `mass_bounce` | Distinguishes wipes that spare rocks/enchantments/graveyards from *Farewell* / *Cyclonic Rift*. |
| `protection_outcome` | `none` \| `countered` \| `saved_board` \| `saved_commander` \| `regenerated_or_phase` | Records whether hand protection stopped or blunted the wipe. |
| `pre_wipe_established` | `true` \| `false` | Separates genuinely established boards from early slow starts (required for fair conditioning). |
| `pre_wipe_mana_sources` | Integer (`>= 0`) | Total mana from lands + surviving/pre-wipe rocks/dorks immediately prior to wipe. |
| `pre_wipe_hand_size` | Integer (`>= 0`) | Primary predictor of post-wipe rebuild speed (`cards in hand`). |
| `pre_wipe_creatures` | Integer (`>= 0`) | Creature count before wipe (tokens + nontokens). |
| `pre_wipe_nonland_engines` | Integer (`>= 0`) | Nonland draw/recursion/value artifacts, enchantments, or planeswalkers before wipe. |
| `pre_wipe_commander_in_play` | `true` \| `false` | Indicates whether wipe increases future commander tax. |
| `commander_tax_after_wipe` | Integer (`0, 2, 4, ...`) | Exact additional mana tax (`{2}` per prior cast) owed on next commander cast. |
| `recovery_criterion_id` | `REC-CREATURE` \| `REC-POLYMORPH` \| `REC-NONCREATURE` \| `REC-RAMP` \| `REC-GRAVEYARD` | Links outcome directly to the pre-registered objective rule in `BOARDWIPE_RECOVERY_EXPERIMENT.md`. |
| `recovered` | `true` \| `false` | Did tracked player satisfy `recovery_criterion_id` before censoring? |
| `own_turns_to_recovery` | Integer (`>= 0`) or empty when `recovered=false` | Primary target variable (`0` = saved/unaffected; `1..N` = own turns after wipe). |
| `censored_reason` | `none` \| `player_eliminated` \| `pod_ended` \| `wipe_cascade` \| `horizon_reached` | Identifies early game end or supervening wipe (`censored_reason != none` when `recovered=false`). |
| `notes` | Short text (max ~120 chars, optional) | Edge cases (e.g., *Farewell exiled graveyard + artifacts*, *Heroic Intervention*). |

---

## 3. Illustrative Example (Documentation Only — Do Not Add to Template CSV)

Suppose in a Bracket 3 pod, a tracked *Hakbal* deck (`Seat 2`) establishes 4 Merfolk + *Hakbal* by turn `5` (`pre_wipe_established=true`, `6` mana sources, `3` cards in hand). Seat 4 resolves *Wrath of God* (`creature_destroy`), sending *Hakbal* back to the Command Zone (`commander_tax_after_wipe=2`). On the tracked player's turn `6` (`+1`) they only replay 1 mana rock and *Vodalian Hexcatcher*; on turn `7` (`+2`) they recast *Hakbal* (`6` mana) + *Kumena*, reaching `REC-CREATURE`:

```text
game_id=G-20261220-01, session_id=S-20261220-A, split=dev, deck_id=precon_simic_base,
deck_version=v1.0, commander_name="Hakbal of the Surging Soul", archetype=creature_gowide,
pod_bracket=3, seat_order=2, wipe_event_num=1, wipe_turn_self=5,
wipe_type=creature_destroy, protection_outcome=none, pre_wipe_established=true,
pre_wipe_mana_sources=6, pre_wipe_hand_size=3, pre_wipe_creatures=4,
pre_wipe_nonland_engines=1, pre_wipe_commander_in_play=true, commander_tax_after_wipe=2,
recovery_criterion_id=REC-CREATURE, recovered=true, own_turns_to_recovery=2,
censored_reason=none, notes="T7 recast Hakbal+Kumena after T5 Wrath"
```

---

## 4. Strict Separation of Development Games (`dev`) vs. Held-Out Evaluation Games (`holdout`)

1. **Cluster-Level Pre-Assignment (Zero Outcome Leakage):**
   - Every `session_id` (playnight/pod batch) is assigned **`dev` (~60%)** or **`holdout` (~40%)** *before games begin* (or deterministically by hashing `session_id`), stratified by `archetype` and `pod_bracket`. Never assign individual rows/wipes from the same `game_id` or `session_id` to different splits.
2. **Physical File & Access Separation:**
   - **Dev logs (`boardwipe_logs_dev.csv`):** May be reviewed by both Antigravity and Codex to calibrate wipe-type behavior, hold-back rules, and graveyard/engine tracking in `SequencedSimulator`.
   - **Holdout logs (`boardwipe_logs_holdout.csv`):** Kept **outside Git** (and outside Codex's workspace/prompts), pre-registered solely via a committed **SHA-256 hash** and aggregate split counts (`N` per archetype) in `docs/validation/`.
3. **Deck-Version Pinning:**
   - Predictions are evaluated against the **exact archived `decklist` + `deck_version`**, never a post-hoc updated list.
4. **One-Shot Blind Evaluation:**
   - Only after Codex freezes a candidate simulator commit (with fixed recovery rules and weights) does Antigravity run the frozen simulator on `holdout` decklists and compare predicted Kaplan–Meier recovery curves, median `own_turns_to_recovery`, and pre-wipe conditioning rates against the logged `holdout` potjes.

---

## 5. Automated Schema Validation & Summary CLI

Validate logged game CSVs and summarize `dev` Kaplan–Meier recovery curves via [`boardwipe_eval.py`](../../engine/benchmarks/validation/boardwipe_eval.py):

```sh
cd engine
# Validate CSV headers, allowed enums, recovery/censor invariants, and zero session/game split leakage
.venv/bin/python -m benchmarks.validation.boardwipe_eval validate ../docs/validation/boardwipe_recovery_log_template.csv

# Compute dev-only Kaplan-Meier cumulative recovery rates, 95% Wilson CIs, and pre-wipe establishment conditioning
.venv/bin/python -m benchmarks.validation.boardwipe_eval summarize /path/to/boardwipe_logs_dev.csv --split dev
```

- **Holdout protection:** Selecting `--split holdout` or `--split all` raises a hard error unless `--allow-holdout` is explicitly passed during a frozen one-shot evaluation.


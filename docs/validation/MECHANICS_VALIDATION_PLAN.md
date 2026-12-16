# Independent Mechanics Validation Plan & Framework Specification

- **Baseline Reference:** `main` (`e3ea727`)
- **Validation Owner:** Antigravity
- **Target Suite Location (Priority 2):** [`engine/benchmarks/validation/`](../../engine/benchmarks/validation/) and [`engine/tests/test_mechanics_validation.py`](../../engine/tests/test_mechanics_validation.py)
- **Companions:** [`MECHANICS_ENGINE_REVIEW.md`](MECHANICS_ENGINE_REVIEW.md), [`CODEX_NEXT_ACTIONS.md`](CODEX_NEXT_ACTIONS.md)

---

## 1. Purpose & Design Principles

Existing checks inside `engine/benchmarks/` mix parser development fixtures with evaluation samples (for instance, the `57:3` cue-filtered audit sample in PR #30 or self-regression probes in PR #33). As we transition MTGRanking toward a **hybrid deterministic + offline NLP/ML + symbolic interaction** engine, we need an independent benchmark that obeys six strict rules:

1. **Independent Oracle Ground Truth:** Expected outcomes are authored directly from official Scryfall Oracle wording and the Magic: The Gathering Comprehensive Rules (CR), **never** derived from existing `signals.py` or `mechanics.py` outputs.
2. **Balanced Positive & Adversarial Negatives:** Every level and category pairs canonical positive cards with realistic traps (opponent-only actions, replacement multipliers, restriction/tax cards, keyword mentions in unrelated text, illegal actions, deceptive keyword-overlap non-synergies, and genuine low-keyword-overlap synergies).
3. **Never Confuse Coverage Levels (A through E):** Passing sentence extraction (Level A) never proves action legality (Level C), state resolution (Level D), or deck-level interaction validity (Level E).
4. **Never Hide False Positives Under `UNSUPPORTED`:** If a negative test targets an unimplemented mechanic (e.g., *Teferi's Ageless Insight* replacement-only draw) and the parser emits a positive signal (`draw: provides`), the outcome is **`FP`**, never `UNSUPPORTED`.
5. **Separate Dev Regression Cases from Private Holdouts:** Development cases live transparently in `engine/benchmarks/validation/cases/` to block regressions in CI. Genuinely held-out cases remain private outside Git until the candidate engine version is frozen and cryptographically committed.
6. **PR #32 Governance Preserved:** The frozen 100-card blind draw review (`ecb1ec62`) remains untouched until Reviewer 2 finishes labeling and consensus adjudication occurs. Even once scored, a single binary draw question cannot authorize architecture selection for all mechanics—Levels A–E across all 15 categories must inform the hybrid design.

---

## 2. Five Independent Evaluation Levels (A–E)

| Level | Code Name | Modules Under Test | What It Validates | Example Pass / Fail Criterion |
| --- | --- | --- | --- | --- |
| **A** | `A_oracle_interpretation` | `signals.extract_profile`, `attributes.attributes` | Front-face signal direction (`provides`/`uses`), actor attribution, `colors_produced`, `activation_speed`, `summoning_sick_relevant`, explicit abstinence vs hallucination | Positive: *Consecrated Sphinx* emits `draw: provides`. Negative: *Alhammarret's Archive* does **not** emit `draw: provides`; *Diabolic Edict* does **not** emit controller `sacrifice_creature: provides`. |
| **B** | `B_structured_representation` | `mechanics.describe`, `sacrifice.review_sacrifices` | Typed AST fidelity (`Cost`, `Spending`, `Sacrifice`, `Modifier`, `Attach`, `Ability`, `unknown` vs abstention, multi-face separation) | Positive: *Mishra's Workshop* yields artifact-only `Spending`; *Seal of Cleansing* yields `sacrifice_self` or `Sacrifice`; *Shuko* parses `Equip {0}`. Negative: `"with flying"` abstains cleanly into `unparsed`/`unknown`. |
| **C** | `C_legal_action` | `mechanics_lab.enter`, `activate`, `pay_printed_mana`, `Sacrifice.candidates` | CR action legality: tapping, summoning sickness, color vs generic vs explicit `{C}`, restricted mana eligibility, multi-action payment feasibility, alternative sacrifice choice matching, sorcery equip windows, planeswalker/unknown handling | Positive: `pool="GU"` casts *Sol Ring* (`{1}`) then *Llanowar Elves* (`{G}`); `restricted=[U:creature] + pool="CC"` casts *Gingerbrute* then *Delver*. Negative: *Ancient Ziggurat* rejects *Sol Ring*; tapped *Mind Stone* rejects 2nd ability. |
| **D** | `D_effect_resolution` | `mechanics_lab.activate`, `next_turn`, `Board` | Post-resolution state transitions: pool conservation, restricted expiration at `next_turn`, attachment updates, 0-toughness SBA vs sacrifice distinction, equipment-removal cascade SBA, `exile_instead` replacement scope, death triggers & draw counts | Positive: Removing `+0/+2` equipment from a *Skullclamp*-ed 1/1 triggers 0-toughness SBA & 2 draws; double *Skullclamp* on 2/2 draws 4. Negative: `exile_instead` prevents death trigger on *Skullclamp* without blocking sacrifice cost; opponent-only *Leyline* does not exile controller graveyard. |
| **E** | `E_contextual_interaction` | `strategy.graph`, `specificity.link_constraints` | Directed card-pair & multi-face deck interactions: distinguishing cast-vs-land, positive synergy, low-keyword-overlap synergy, deceptive keyword trap, downside inversion, and explicit anti-synergy | Positive: *Bitterblossom* → *Skullclamp*; *Reanimate* → *Syr Konrad*; *Nature's Lore* → *Scute Swarm*. Negative: *Seat of the Synod* must **not** link to *Jhoira*; *Ephemerate* must **not** link to *Leveler*; *Gamble* must **not** positively link to *Necropotence*; *Solemnity* + *Hardened Scales* flagged as conflict/anti-synergy. |

---

## 3. Fifteen Required Mechanical Categories

Target initial corpus size: **~195–210 public development cases** (12–16 per category, distributed across Levels A–E) plus **~45 private held-out cases**:

1. `mana_and_ramp` — basic/dual/fetch lands, mana rocks, dorks, `{C}` vs generic, subtyped ramp (*Nature's Lore*, *Farseek*), restricted mana (*Mishra's Workshop*, *Ziggurat*, *Omen Hawker*, *Jegantha*), payment ordering.
2. `draw_and_card_advantage` — direct draw, self-targetable (`target player` — *Ancestral Recall*, *Sign in Blood*), symmetrical (*Howling Mine*), opponent-triggered (*Rhystic Study*, *Consecrated Sphinx*), impulse exile, draw replacements (*Archive*, *Teferi's Ageless Insight*), opponent-only / draw locks (*Narset*, *Spirit of the Labyrinth*).
3. `removal_and_protection` — spot removal, bounce, edicts, board wipes, indestructible/hexproof/ward grants, *Collector Ouphe*/*Cursed Totem*/*Torpor Orb* hatebears, self-protection (*Teferi's Protection*, *Heroic Intervention*).
4. `sacrifice_and_death_triggers` — free/costed outlets (*Ashnod's Altar*, *Phyrexian Tower*), alternative kinds (*Deadly Dispute*), multi-permanent & qualified rejections (*with flying*), controller self-sacrifice (*Seal of Cleansing*), edicts (*Diabolic Edict*, *Innocent Blood*, *Grave Pact*), `"Any player"` / `"Only opponents"` activations, death listeners (*Blood Artist*, *Mayhem Devil*).
5. `tokens_and_creature_types` — creature vs noncreature artifact tokens (Treasure, Clue, Blood, Food), reminder-text exclusion vs keyword action (*Investigate*), token doublers (*Parallel Lives* = replacement, NOT generator), kindred triggers, Changeling/Outlaws/Party assignment.
6. `counters_and_stat_mods` — `+1/+1` placement vs replacement (*Hardened Scales*, *Branching Evolution*), self-only vs shared counters (*Managorger Hydra* vs *Fathom Mage*), *Proliferate*, keyword-counter / age counters, static anthems, *Solemnity*.
7. `equipment_and_auras` — clean Equip, Equip with reminder text (*Shuko*, *Swiftfoot Boots*), non-mana Equip/Reconfigure (*Lion Sash*), `+P/-T` SBA (*Skullclamp*), Aura permanent-controller vs card-controller traps (*Enchanted creature's controller*), equip-only-as-sorcery & self-equip rejections.
8. `graveyard_and_recursion` — self-mill, reanimation onto battlefield (*Reanimate*, *Animate Dead*, *Victimize*, *Living Death*), return-to-hand (*Bala Ged Recovery*), escape (*Underworld Breach*), self-recursion (*Gravecrawler*, *Spit Flame*), grave hate (*Rest in Peace*, *Leyline of the Void*).
9. `replacement_effects` — draw/life/counter/token/mana doublers (*Teferi's Ageless Insight*, *Angel of Vitality*, *Hardened Scales*, *Anointed Procession*, *Nyxbloom Ancient*), graveyard exile vs library shuffle (*Rest in Peace*, *Kalitas*, *Blightsteel Colossus*), ETB tapped modifiers (*Blind Obedience* vs *Shocklands*), *Necropotence* discard-exile replacement.
10. `conditional_abilities` — `"as long as"` / *Metalcraft* (*Mox Opal*), *Threshold*, *Delirium*, once-per-turn limits, opponent-conditional payoffs (*Consecrated Sphinx*, *Waste Not*), `"Only during your turn"`, `"Unless they pay {2} or ..."`, pain/life-loss conditions.
11. `alternative_costs` — *Kicker*, *Overload*, *Flashback*, *Escape*, *Evoke*, *Suspend*, *Channel*, `"pay {4} or sacrifice"`, free spells (*Fierce Guardianship*), X/Phyrexian/Hybrid/Snow printed mana handling.
12. `activated_and_triggered` — multiple abilities sharing tap/sacrifice resource (*Mind Stone*, *Commander's Sphere*, *Phyrexian Tower*), ETB/attacks/dies/cast triggers, keyword actions inside reminder text (*Investigate*, *Connive*, *Explore*), planeswalker loyalty vs activated permanent timing, summoning sickness (`Flash, haste`).
13. `multi_face_cards` — `modal_dfc` (*Bala Ged Recovery*, *Valki*), `transform` (*Delver of Secrets*), `split` (*Depose // Deploy*, *Fire // Ice*), `aftermath` (*Commit // Memory*), `adventure` (*Bonecrusher Giant*, *Virtue of Persistence*), face-separation & back-face graph integration.
14. `positive_synergies` — genuine synergies sharing few or non-obvious keywords (*Bitterblossom* + *Skullclamp*, *Sign in Blood* + *Sheoldred*, *Thraben Inspector* + *Academy Manufactor*, *Nature's Lore* + *Scute Swarm*, *Dark Depths* + *Thespian's Stage*, *Reanimate* + *Syr Konrad*, *Isochron Scepter* + *Dramatic Reversal*).
15. `anti_synergies` — structural conflicts & deceptive keyword overlaps (*Rest in Peace* + *Blood Artist*/*Underworld Breach*, *Solemnity* + *Hardened Scales*, *Torpor Orb* + *Mulldrifter*, *Collector Ouphe* + *Sol Ring*, *Spirit of the Labyrinth* + *Rhystic Study*, *Glorious Anthem* + *Skullclamp* + 1/1s, *Ephemerate* + *Leveler*, *Lonely Sandbar* + *Shark Typhoon*, *Gamble* + *Necropotence*, *Seat of the Synod* + *Jhoira*).

---

## 4. Metrics & Confusion-Matrix Definitions

For every test case, [`evaluator.py`](../../engine/benchmarks/validation/evaluator.py) assigns exactly one outcome:

| Outcome | Definition |
| --- | --- |
| **`TP`** | Positive polarity AND engine satisfied expected rule behavior without error. |
| **`TN`** | Negative polarity AND engine cleanly rejected / did **not** emit the forbidden signal, action, or link. |
| **`FP`** | Negative polarity AND engine falsely emitted a forbidden signal, permitted an illegal action, or produced a forbidden/inverted synergy link (**always `FP` even if tagged `unsupported_mechanic`**). |
| **`FN`** | Positive polarity AND engine asserted an incorrect negative output (e.g., wrong channel, wrong event, unexpected exception, silently ignored ability without abstaining). |
| **`ABSTAIN`** | Engine explicitly flagged inability to decide safely (e.g., populated `face.unknown` / `unparsed_sacrifices` or raised `Unmodeled board text`) on a supported or limited mechanic without triggering a false positive. Split by `abstained_positive` vs `abstained_negative`. |
| **`UNSUPPORTED`** | Tagged `unsupported_mechanic` AND did not emit a false positive (tracked separately so unimplemented features never inflate `FN` or false-alarm CI while still exposing true coverage gaps). |

Reported summary metrics (overall, per Level `A–E`, and per Category `1–15`):
- **Precision** = `TP / (TP + FP)` (selective reliability when engine asserts positive)
- **Strict Recall** = `TP / (TP + FN + ABSTAIN_pos)` (fraction of positive ground-truth cases correctly resolved without missing or abstaining, within supported/attempted scope; also report **Supported Recall** = `TP / (TP + FN)`)
- **Explicit Abstention Rate** = `ABSTAIN / total`
- **Unsupported Rate** = `UNSUPPORTED / total`
- **Attempted Coverage** = `(TP + FP + TN + FN) / total` (and **Supported Pass Coverage** = `(TP + TN) / total`)
- **Attempted Accuracy** = `(TP + TN) / (TP + FP + TN + FN)`

---

## 5. CI Monotonic Regression Policy (`baseline.json`)

The Pytest suite ([`engine/tests/test_mechanics_validation.py`](../../engine/tests/test_mechanics_validation.py)) enforces two monotonic rules:
1. **Zero Regressions on Passing Cases:** Every case listed in `baseline.json["must_pass_ids"]` must evaluate to `TP` or `TN`.
2. **Zero New False Positives & Zero Untracked Failures:** Any `FP`, `FN`, or `ABSTAIN` must be explicitly recorded in `baseline.json["allowed_non_pass"]`, and `FP <= baseline.json["max_fp_total"]`.
3. **Rewarding Improvements Automatically:** When a Codex PR fixes an `allowed_non_pass` bug so that it passes (`TP`/`TN`), CI **remains green** automatically; only the baseline file needs to be promoted to lock the new gain permanently.

---

## 6. Held-Out Anti-Leakage Protocol

- **Private Holdout V1 (~45 cases):** Stored strictly outside Git in scratch with a SHA-256 commitment recorded in `engine/benchmarks/validation/README.md`. Zero overlapping primary cards or case IDs with the public `cases/` suite.
- **Usage Rule:** Do **not** share raw holdout cards or answers with parser/model development before freezing a release checkpoint (`vX.Y`). After Codex freezes a candidate PR/tag, Antigravity runs `python -m benchmarks.validation.runner --cases <holdout> --summary` and reports only aggregate level/category metrics plus generalized failure patterns (never tuning directly on individual holdout items).

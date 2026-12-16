# Independent Validation Audit — `main` through PR #51 (`8c667a0`)

- **Reviewed Commit:** [`8c667a0`](../../PROGRESS.md) (`Merge pull request #51 from NoBodyEpic15/fix/qualify-synergy-by-printed-event`)
- **Prior Audited Baseline:** [`a075093`](PR39_PR40_REVIEW.md) (PR #39 targeting + PR #40 sacrifice attribution, `N = 244`)
- **Author:** Antigravity (Independent Validation & QA)
- **Blinding & Scope Attestation:** Zero edits to `engine/app/`, `database/`, or `frontend/`. Private `v1` holdout (`N = 45`, SHA-256 `36ba3ef5...`) and PR #32 blind draw files / Reviewer 1 labels (`844af661...`) remain unopened and untouched. **Open Item:** PR #32 blind draw review (`N = 100`, `ecb1ec62`) still lacks a second independent human reviewer (**Reviewer 2**) before joint adjudication and scoring.

---

## 1. Executive Summary & Public Validation Progression (`a075093` → `8c667a0`)

Running the **untouched `N = 244` public validation suite** directly on `main` (`8c667a0`) demonstrates a major jump in precision and rules accuracy across PRs #45, #46, #47, #48, #50, and #51 with **zero regressions** against `must_pass_ids`:

| Suite Snapshot | `N` | `TP` | `FP` | `TN` | `FN` | `ABSTAIN` (`+`/`-`) | `UNSUP` | Precision | Strict Recall | Attempted Cov | Attempted Acc |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| Prior Baseline (`a075093`, PR #43) | 244 | 71 | 21 | 72 | 36 | 23 (`+20`/`-3`) | 21 | 77.2% | 55.9% | 82.0% | 71.5% |
| **Untouched Suite on `8c667a0`** | **244** | **88** | **2** | **91** | **27** | **16** (`+13`/`-3`) | **20** | **97.8%** | **68.8%** | **85.2%** | **86.1%** |
| **Expanded Suite on `8c667a0`** *(post fixture fixes + 14 new cases)* | **258** | **94** | **4** | **95** | **29** | **16** (`+13`/`-3`) | **20** | **95.9%** | **69.1%** | **86.1%** | **85.1%** |

**Highlights on untouched `N = 244` (`36` cases newly passing, `0` regressions):**
- Level B (`B_structured_representation`) reached **100.0% Precision & 100.0% Attempted Accuracy** (`TP=23`, `TN=18`, `FP=0`, `FN=0`, `ABSTAIN=8`).
- Level D (`D_effect_resolution`) reached **100.0% Precision & 100.0% Attempted Accuracy** (`TP=28`, `TN=4`, `FP=0`, `FN=0`, `ABSTAIN=6`).
- Only **`2` FPs** remained in the untouched 244-case corpus: **`LA-045`** (real `attributes.py` bug on `"Flash, haste"`) and **`LC-032`** (identified below as a **test fixture defect** using 2-mana *Omen Hawker* instead of a 1-mana source). Adding targeted real-Oracle PR #51 probes uncovered **`3` new Level E `FP`s** (`LE-053`, `LE-054`, `LE-055`).

---

## 2. Old Backlog Reconciliation (`CODEX_NEXT_ACTIONS.md` vs. Merged PRs #45–#51)

| Prior Rank | Backlog Item (`a075093`) | Merged PR(s) | Status on `8c667a0` | Verified Suite Evidence & Remaining Gap |
| --- | --- | --- | --- | --- |
| **Rank 1 (P0)** | PR #40 follow-ups: `"Any opponent may activate this ability."` + asymmetric `"another"` (`sacrifice.py`) | **PR #45** | **RESOLVED** | `LA-057`, `LA-061`, `LB-025`, `LB-048`, `LE-050` all passed (`FP/ABSTAIN → TP/TN`). |
| **Rank 2 (P0)** | Replacement doublers (`instead`), `\blifelink\b` keyword mention, `OTHER` opponent-trigger split + disjunctive `or <action>`, *Shark Typhoon* self-cycling | **PR #45** | **RESOLVED** | `LA-015`, `LA-018..022`, `LA-036`, `LA-037`, `LA-040`, `LE-023`, `LE-026`, `LE-027`, `LE-028` (`13/13` cases) all turned `TP/TN`. |
| **Rank 3 (P0)** | `mechanics_lab`: `enter()` Planeswalker/Battle, `board.identity` casing, `pay_printed_mana` `unknown` guard, exact mana payment ordering | **PR #46** | **MOSTLY RESOLVED** *(Caller-Lookahead Scope)* | `LC-008`, `LC-009`, `LC-040`, `LC-041`, `LC-044` (`Afflict → Dreadbore`), `LD-015` (`WBBCCC`) all passed. Sequential `pay_printed_mana()` calls without caller `reserve_for=` (`LC-006`, `LC-007`) remain `known_limitation` by design. |
| **Rank 4 (P1)** | Reminder text stripping + benign combat keywords vs board-wide `if any(unknown)` lock | **PR #47, #48** | **PARTIALLY RESOLVED** | `LB-005` (*Forest*), `LB-013` (*Shuko*), `LB-015` (*Swiftfoot Boots* abstains cleanly), `LC-017` (*Birds of Paradise*), `LC-031` passed. Unmodeled optional scry/pain taps (`Adarkar Wastes`, `Quandrix Campus`) no longer block known mana abilities; `Temple of Enlightenment` ETB scry still blocks appropriately. |
| **Rank 5 (P1)** | Multi-face `extract_profile()` (`split`, `adventure`, `aftermath`, `room`, `prepare`, `flip`) + `back_face_signals` | **PR #50** | **PARTIALLY RESOLVED** *(Explanatory Only)* | `LA-052` (*Virtue of Persistence*), `LA-053` (*Commit // Memory*), and fixed `LA-051` (*Depose // Deploy*) pass cleanly in `back_face_signals`. Graph wiring (`LE-014`, `LE-016`) intentionally excluded from `strategy.graph()`. |
| **Rank 6 (P1)** | Typed Effect & Constraint IR (`cast` vs land ETB, downside vs payoff, anti-synergies) | **PR #51** | **PARTIALLY RESOLVED** | `LE-021`, `LE-022` (`Seat of the Synod` vs *Jhoira*/*Sai*), `LE-024` (*Ephemerate*→*Leveler*) passed. Gaps remain on `noncreature`/`enchantment` cast triggers (`LE-053`, `LE-054`), other ETB downsides (`LE-055`), plural/compound artifact counts (`LA-064`, `LA-065`), discard-in-context, and anti-synergies (`LE-035..048`). |
| **Rank 7 (P2)** | `attributes.py` (`ANY_COLOR` on *Arcane Signet*/*Command Tower*, `"Flash, haste"`, *Seal of Cleansing*) | — | **OPEN** | Verified untouched on `8c667a0`: *Arcane Signet* `colors_produced == []` (`LA-007`), *Command Tower* `[]` (`LA-008`), `"Flash, haste"` `summoning_sick_relevant == True` (`LA-045` FP), *Seal of Cleansing* still abstains (`LA-026`, `LB-024`, `LD-026`). |
| **Rank 8 (P2)** | `use_permanent()` stack queuing (`LD-038`), `SPENDING` expansions, *Jegantha*, CR 302.6, targeted replacements | **PR #48** *(partial)* | **PARTIALLY RESOLVED** | **PR #48 resolved `LD-038`** (*Skullclamp* + altar trigger queuing & LIFO ordering). Remaining items (`LB-003/004`, `LC-033`, `LD-011/012/027/029`) stay open. |
| **Rank 9 (P2)** | High-impact recall: subtyped land ramp (*Nature's Lore*), *Reanimate*, *Proliferate*, *Investigate*, *Sign in Blood*, *Skullclamp*+*Bitterblossom*, *Changeling* | — | **OPEN** | Untouched (`LA-001..003`, `LA-012..014`, `LA-033`, `LA-039`, `LA-041..042`, `LE-002..008`, `LE-015`). |
| **Rank 10 (P3)** | Cached `profile()` Pydantic round-trip overhead, `observe()` bugs, `mechanics_labels.json` balance | — | **OPEN** | `profile()` in `signals.py:258` still calls `Profile.model_validate_json(...)` per lookup. |

---

## 3. Detailed Oracle Verification — PR #48, PR #50, PR #51, and `LA-051`

### 3.1 PR #48 — *Skullclamp* + *Ashnod's Altar* & Optional Land Activations

| Probe Case (Real Oracle Cards) | Expected (MTG CR) | Observed on `8c667a0` (`spell_lab` / `mechanics_lab`) | Classification | Validation ID |
| --- | --- | --- | --- | --- |
| *Skullclamp* equipped to 2/2 *Runeclaw Bear*, sac to *Ashnod's Altar* (`Sacrifice a creature: Add {C}{C}.`) via `use_permanent` | Mana ability resolves immediately (`pool="CC"`); Bear dies & unattaches Clamp; `Draw(2)` queues on stack (`stack_len=1`, `draws=0`); `resolve()` draws `2`. | `events=('sacrifice','dies','add:CC','trigger')`, `pool='CC'`, `stack=(Draw(2),)`, `attached_to=None`; `resolve()` → `draws=2`. | **Verified Pass** *(CR 603.3 / 605.3b)* | `LD-038` (`TP`) |
| *Skullclamp* (`Equip {1}`, `use_permanent` idx `2`, `sorcery_window=True`) onto 1/1 *Llanowar Elves* | Equip attaches, `+1/-1` SBA kills 1/0 Elf, unattaches Clamp, queues `Draw(2)` on stack (`stack_len=1`, `draws=0`). | `events=('equip','zero_toughness','dies','trigger')`, `objects=['clamp']`, `stack=(Draw(2),)`, `draws=0`; `resolve()` → `draws=2`. | **Verified Pass** *(CR 704.5f)* | `LD-041` (`TP`, new) |
| *Skullclamp* equipped to Bear, sac to `{1}, Sacrifice a creature: Draw a card.` (`use_permanent`) | Trigger (`Draw(2)`) sits ABOVE `ActivatedDraw(1)` on stack (LIFO); 1st `resolve()` draws `2`, 2nd draws `1`. | `stack=(ActivatedDraw(1), Draw(2))`; 1st `resolve()` → `draws=2`, `stack_len=1`; 2nd `resolve()` → `draws=3`. | **Verified Pass** *(CR 601.2 / 603.3)* | `LD-040` (`TP`, new) |
| *Skullclamp* + *Ashnod's Altar* under `exile_instead=True` (*Rest in Peace*) | `{C}{C}` added, Bear exiled, Clamp does NOT trigger (`stack_len=0`, `draws=0`). | `events=('sacrifice','exile','add:CC')`, `pool='CC'`, `stack=()`, `exile=['Runeclaw Bear']`. | **Verified Pass** *(CR 614.6)* | `LD-039` (`TN`, new) |
| *Ashnod's Altar* (`use_permanent`) while `state.stack` is non-empty | CR 605.3a allows mana abilities while spells/triggers are on stack; `use_permanent` raises `ValueError("Isolated activation requires an empty stack")`. | Raised `ValueError: Isolated activation requires an empty stack`. | **Intentional Limitation** *(Documented in `SPELL_LAB.md`)* | — |
| *Phyrexian Altar* (`Sacrifice a creature: Add one mana of any color.`) + *Skullclamp* | `describe()` parses `any_color` mana + controller sacrifice cost cleanly (`blocking_text == ()`). | `abilities=(Ability(kind='activate', choice=Sacrifice(...), effect=Mana(..., restriction='any_color')),)`. | **Verified Pass** | — |
| Optional scry / pain lands (*Adarkar Wastes*, *Quandrix Campus* vs *Temple of Enlightenment*, *City of Brass*) | Pain tap & optional `{4},{T}: Scry 1` stay unusable/unknown without blocking basic mana tap; triggered ETB/tap lands (`Temple`, `City`) stay blocked globally. | `Adarkar Wastes` & `Quandrix Campus` have `blocking=()`; `Temple` & `City` have `blocking=(trigger,)`. | **Verified Pass** *(Conservative Safety)* | — |

---

### 3.2 PR #50 — Alternate Faces (*Depose // Deploy*, *Commit // Memory*) & `LA-051` Investigation

#### Dedicated Finding on `LA-051` (Fixture Bug vs. Engine)
- **Expected:** Check whether *Depose // Deploy* emits `("creature_token", "provides")` when `back_face_signals` are included.
- **Observed on `8c667a0` before edits:** `LA-051` failed as **`FN`** (`observed=[('draw','provides'),('instant','provides'),('noncreature','provides')]`).
- **Root Cause:** Inspecting [`engine/benchmarks/validation/cases/level_a_oracle.json`](../../engine/benchmarks/validation/cases/level_a_oracle.json) and [`evaluator.py#L63`](../../engine/benchmarks/validation/evaluator.py#L63) confirmed `"include_back_face_signals": true` had been placed inside `"expected"` rather than `"setup"` (`setup: {}`). Therefore `evaluator.py` never appended `prof.back_face_signals`! Meanwhile `extract_profile(DEPOSE_DEPLOY).back_face_signals` already emitted `('instant', 'provides')`, `('noncreature', 'provides')`, `('life_gain', 'provides')`, `('token', 'provides')`, `('artifact_token', 'provides')`, `('artifact_creature', 'provides')`, and **`('creature_token', 'provides')`**. Also noted a redundant `if/else` in `evaluator.py:77-80` where negative `back_face_channel` assertions were ignored unless checked cleanly.
- **Classification:** **`Test/Fixture Issue`** (`LA-051` fixed by moving `"include_back_face_signals": true` into `"setup"`, now passing as `TP`; `evaluator.py` negative `back_face_channel` branch fixed too).

#### Other Multi-Face Probes on `8c667a0`

| Card (`Layout`) | Expected (MTG Rules) | Observed on `8c667a0` | Classification | Validation ID |
| --- | --- | --- | --- | --- |
| *Depose // Deploy* (`split`) | Front `Depose`: `instant`, `noncreature`, `draw` (MV 2); Back `Deploy`: `creature_token`, `artifact_creature`, `life_gain` (MV 4) isolated in `back_face_signals` without automatic `graph()` leaks. | Front has only `('instant','noncreature','draw')`; back has all 5 `Deploy` signals; `graph(Depose, Impact Tremors, Altar)` emits `0` links (`LE-016` stays unlinked). | **Verified Pass** (`LA-051` / `LA-062`); **Intentional Graph Limit** (`LE-016`) | `LA-051`, `LA-062`, `LE-016` |
| *Commit // Memory* (`split`, Aftermath) | Front `Commit`: `instant`, `noncreature` (NO `draw`); Back `Memory`: `sorcery`, `noncreature`, `draw` (via shared wheel draw when `explanatory=True`). | Front `Commit`: `[('instant','provides'),('noncreature','provides')]`; Back `Memory`: includes `('draw','provides')`; `graph(Commit//Memory, Sheoldred, Kess)` links ONLY `instant -> Kess` (never `Memory`'s `draw -> Sheoldred`). | **Verified Pass** *(Aftermath graveyard-only cast restriction not yet modeled as graveyard trigger/constraint)* | `LA-053`, `LA-063` |
| *Wheel of Fortune* / *Windfall* (single-face) | Controller and each opponent draw 7 / X cards; front-face parser omits `SHARED_DRAW`. | Front `signals` emit only `sorcery`, `noncreature` (zero `draw: provides`). | **Intentional Limitation** (`SHARED_DRAW` gated by `explanatory=True`) | — |
| *Virtue of Persistence // Locthwain Scorn* (`adventure`) & *Bonecrusher Giant // Stomp* (`adventure`) | Front retains main permanent types/effects; Adventure instant/sorcery sits in `back_face_signals` (`Locthwain Scorn` `life_gain`, `Stomp` `instant`/`noncreature`). | Matches expected on both cards (`LA-052` flipped `FN → TP`). | **Verified Pass** | `LA-052` |
| *Valki, God of Lies // Tibalt* (`modal_dfc`) | Front 2-MV creature; back 7-MV planeswalker + `mana:R`. | Front & back cleanly separated (`LA-054` `TP`); `LE-014` (`graph()` does not consume `back_face_signals`) remains `FN`. | **Intentional Limitation** | `LA-054`, `LE-014` |

---

### 3.3 PR #51 — Artifact/Enchantment Lands (`cast` vs. ETB vs. Artifact-Count) & Blink Downsides

| Probe Pair (Real Oracle Cards) | Expected (MTG CR 305.1 / Rules) | Observed on `8c667a0` | Classification | Validation ID |
| --- | --- | --- | --- | --- |
| *Seat of the Synod* (`Artifact Land`) → *Jhoira, Weatherlight Captain* / *Sai, Master Thopterist* / *Vedalken Archmage* | Artifact lands are **played**, NEVER cast (`CR 305.1`); **0** `historic`/`artifact` cast links. | `0` links (`demand_event_scope` classifies all three as `"cast"`). | **Verified Pass** | `LE-021`, `LE-022` |
| *Seat of the Synod* / *Darksteel Citadel* / *Urza's Saga* → *Kykar, Wind's Fury* / *Whirlwind of Thought* (`"Whenever you cast a noncreature spell"`) | Artifact & enchantment lands emit `noncreature: provides` (`type`), yet are NEVER cast (`CR 305.1`) → **0** links expected. | **Emits false `(Seat -> Kykar, noncreature)`**, `(Seat -> Whirlwind, noncreature)`, `(Citadel -> Kykar, noncreature)`, `(Saga -> Kykar, noncreature)`. `EVENT_SCOPE_CHANNELS` in `requirements.py:55` checks ONLY `{"artifact","historic"}`, omitting `"noncreature"`. | **Actual Bug (`FP`)** | `LE-053` (`FP`, new) |
| *Urza's Saga* (`Enchantment Land`) → *Sythis, Harvest's Hand* (`"Whenever you cast an enchantment spell"`) | Enchantment lands are NEVER cast (`CR 305.1`) → **0** links expected. | **Emits false `("Urza's Saga", "Sythis, Harvest's Hand", "enchantment")`**. `requirements.py` omits `"enchantment"` from `EVENT_SCOPE_CHANNELS`. | **Actual Bug (`FP`)** | `LE-054` (`FP`, new) |
| *Seat of the Synod* / *Darksteel Citadel* → *Reckless Fireweaver* / *Kappa Cannoneer* (`"Whenever an artifact you control enters"`) | Artifact lands enter as artifacts → valid `artifact` ETB link expected. | Both emit `(Seat -> Fireweaver, artifact)` and `(Seat -> Kappa, artifact)`. | **Verified Pass** | `LE-051` (`TP`, new) |
| *Seat of the Synod* → *Uthros Research Craft* (line 1: `cast an artifact spell`, line 3: `+1/+0 for each artifact you control`) | Must reject `cast` demand while preserving compatible `for each artifact you control` demand on same channel without duplication. | Single `artifact: uses` with `"for each artifact you control"` evidence; emits `(Seat -> Uthros Research Craft, artifact)`. | **Verified Pass** | `LE-052` (`TP`, new) |
| *Seat of the Synod* → *Ingenious Artillerist* (`"Whenever one or more artifacts you control enter"`) | Artifact land entering triggers plural artifact-ETB wording too → `artifact` link expected. | Emits **0** `uses` signals (`DEMAND["artifact"]` in `signals.py:124` requires singular `"an/another artifact you control enters"`). | **Missing Support (`FN`)** | `LA-064` (`FN`, new) |
| *Seat of the Synod* → *All That Glitters* / *Nettlecyst* (`"for each artifact and/or enchantment you control"`) | Controlled artifact lands increase count → `artifact` link expected. | Emits **0** `uses` signals (`DEMAND["artifact"]` requires `"for each artifact you control"`, missing `"and/or enchantment"`). | **Missing Support (`FN`)** | `LA-065`, `LE-056` (`FN`, new) |
| *Seat of the Synod* → *Thought Monitor* (`Affinity for artifacts`), *Foundry Inspector* (`Artifact spells cost {1} less`), *Urza, Lord High Artificer* / *Meria* (`Tap an untapped artifact`) | Affinity / tap-artifact payoffs benefit from artifact lands (whereas *Foundry Inspector* cast-cost reduction does NOT apply to lands!). | All four emit `0` artifact `uses` signals (note: *Foundry Inspector* not matching land is incidentally safe, while *Urza*/*Meria*/*Thought Monitor* are `FN`s). | **Missing Support (`FN`)** | — |
| *Ephemerate* → *Leveler* (`"When this creature enters, exile all cards from your library."`) | Blinking exiles controller's library repeatedly → **0** positive `blink` link. | `0` links (`_LIBRARY_EXILE` matches). | **Verified Pass** | `LE-024` (`TN`) |
| *Ephemerate* → *Phage the Untouchable* (`"if you didn't cast it from your hand, you lose the game"`) / *Eater of Days* (`"skip your next two turns"`) | Catastrophic negative ETB on blink → **0** positive `blink` link. | **Emits false `("Ephemerate", "Phage...", "blink")` and `("Ephemerate", "Eater of Days", "blink")`**. `_LIBRARY_EXILE` in `specificity.py:11` only matches library exile. | **Actual Bug (`FP`)** | `LE-055` (`FP`, new) |

---

### 3.4 Dedicated Investigation of `LC-032` (`FP` on `8c667a0`)
- **Case Intent:** `"Double-spend single restricted mana rejects second consumer"`.
- **Observed Defect in Test Fixture:** Original `LC-032` spawned *Omen Hawker* (`"{T}: Add {C}{U}. Spend this mana only to activate abilities."`) and two *Mind Stone* (`{1}, {T}, Sacrifice: Draw a card`) activations, expecting `"Insufficient"`. Under MTG CR 106.1, *Omen Hawker* adds **two** mana (`{C}` **and** `{U}`), so activating **both** `{1}` *Mind Stone* abilities legally succeeds (`draws=2`, `pool=""`, `restricted=()`).
- **Classification:** **`Test/Fixture Issue`** (`LC-032` fixed to use 1-mana restricted *Ancient Ziggurat* + `{G}{G}` against two `{1}{G}` creatures — now `TN` — and paired with new positive `LC-047` verifying *Omen Hawker* legally pays two `{1}` activations).

---

## 4. Remaining Active Issues & Recommendations

1. **Close the two remaining `P0`/`P1` false-positive leaks uncovered on `8c667a0`:**
   - Extend `requirements.EVENT_SCOPE_CHANNELS` (`requirements.py` & `DEMAND_RULES`) to check **`"noncreature"`**, **`"enchantment"`**, and **`"instant"` / `"sorcery"`** (in case dual-type lands or future MDFCs supply noncreature/enchantment/spell types without being cast), eliminating `Seat of the Synod → Kykar` (`LE-053`) and `Urza's Saga → Sythis` (`LE-054`).
   - Generalize `specificity._LIBRARY_EXILE` into a clean negative-ETB filter catching `"you lose the game"`, `"skip your next .*turn"`, and similar catastrophic ETBs (`LE-055`).
2. **Fix open Rank 7 (`attributes.py` — `LA-007`, `LA-008`, `LA-045`):** Only **1** `FP` remains in Level A (`LA-045`: add `"flash"` to `attributes.STATIC`), and *Arcane Signet* / *Command Tower* empty `colors_produced` (`LA-007`, `LA-008`) takes `<15` lines.
3. **Close high-value plural/compound artifact patterns (`LA-064`, `LA-065`, `LE-056`) alongside ongoing discard-in-context + card-rules-linking work:** Add `"one or more artifacts you control enter"`, `"artifact(?:s)? and/or enchantment(?:s)? you control"`, `"affinity for artifacts"`, and `"tap an untapped (?:nontoken )?artifact"`.
4. **Blind Draw Review (PR #32):** Recruit/confirm **Reviewer 2** to independently label the `100`-card blind manifest (`ecb1ec62`) so consensus adjudication and `draw_study.py --score` can finally run.

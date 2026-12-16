# Codex Next Actions — Prioritized Card Understanding & Recovery Backlog

- **Prepared By:** Antigravity (Independent Validation)
- **Baseline Commit:** `8c667a0` (`main` after PR #45–#51; prior baseline `a075093`)
- **Source Evidence:** [`PR48_PR50_PR51_REVIEW.md`](PR48_PR50_PR51_REVIEW.md), [`MECHANICS_ENGINE_REVIEW.md`](MECHANICS_ENGINE_REVIEW.md), [`PR39_PR40_REVIEW.md`](PR39_PR40_REVIEW.md), and [`BOARDWIPE_RECOVERY_EXPERIMENT.md`](BOARDWIPE_RECOVERY_EXPERIMENT.md)
- **Public Validation Gate (`8c667a0`, `N = 258`):** `TP=94`, `FP=4`, `TN=95`, `FN=29`, `ABSTAIN=16 (+13/-3)`, `UNSUPPORTED=20` (**Precision: `95.9%`**, **Attempted Accuracy: `85.1%`**; Levels B/C/D at **100.0% Precision**).
- **Alignment Constraint:** Keep production scoring (`formula_version: "2.0.0"`) and R5 API routes **disconnected** until remaining P0/P1 false positives and the boardwipe-recovery requirements below pass independent validation. Do **not** inspect private holdout (`36ba3ef5...`) or PR #32 blind draw labels (`844af661...`); PR #32 still awaits **Reviewer 2**.

---

## 1. Completed / Resolved in Merged PRs #45–#51

- **[x] Rank 1 (PR #45):** Fixed `"Any opponent may activate this ability."` and asymmetric `"another"` (`sacrifice.py`) — `LA-057`, `LA-061`, `LB-025`, `LB-048`, `LE-050` all resolved.
- **[x] Rank 2 (PR #45):** Closed replacement doubler leaks (`"instead"` / `"would"`), `\blifelink\b` keyword mentions, `OTHER` trigger/effect splitting + disjunctive `or <action>`, and *Shark Typhoon* self-cycling (`LA-015`, `LA-018..022`, `LA-036..037`, `LA-040`, `LE-023`, `LE-026..028`).
- **[x] Rank 3 (PR #46):** Added `reserve_for` mana allocation planning across multi-step actions, `enter()` Planeswalker/Battle support, `board.identity` normalization, and `pay_printed_mana` `unknown` guard (`LC-008`, `LC-009`, `LC-040`, `LC-041`, `LC-044`, `LD-015`). *(Caller-supplied `reserve_for` lookahead keeps unreserved sequential `LC-006`/`LC-007` as `known_limitation`.)*
- **[x] Rank 4 & 5 Partial (PR #47, #48, #50):** Stripped reminder text & isolated inert combat keywords for *Forest*, *Shuko*, *Swiftfoot Boots*, *Birds of Paradise*; allowed safe optional scry/pain mana activations without blocking basic taps; separated multi-face `back_face_signals` across `split`, `adventure`, `aftermath`, `room`, `prepare`, `flip`, and `modal_dfc` (`LA-051..053`).
- **[x] Rank 8 Partial (PR #48):** `spell_lab.use_permanent()` queues equipment death triggers (*Skullclamp* + *Ashnod's Altar*) above activated draws on the LIFO stack (`LD-038..041`).
- **[x] Rank 6 Partial (PR #51):** Separated `cast`-only demands from land-compatible artifact/historic ETB & count clauses (`LE-021`, `LE-022`, `LE-051`, `LE-052`) and suppressed library-exile blink traps (`LE-024`).

---

## 2. Active Prioritized Backlog (`8c667a0` Onward)

Ranked strictly by **(1) Severity**, **(2) Affected Card Coverage**, **(3) Impact on Boardwipe Recovery & Deck Evaluation**, and **(4) Dependencies**. *(Excludes discard-in-context & card-rule linking already actively in progress with Codex.)*

| Rank | Priority | Action | Severity | Coverage / Practical Impact | Validation Targets | Dependencies |
| --- | --- | --- | --- | --- | --- | --- |
| **1** | **P0** | Close new `PR #51` cast-only land & negative-ETB `FP` leaks: add `"noncreature"` & `"enchantment"` (and `"instant"`/`"sorcery"`) to `EVENT_SCOPE_CHANNELS` in `requirements.py`; expand `_LIBRARY_EXILE` in `specificity.py` to catch `"you lose the game"` / `"skip your next"` negative ETBs | **High** (`3/4` remaining FPs in suite) | Stops *Seat of the Synod*/*Darksteel Citadel*/*Urza's Saga* from falsely feeding *Kykar*, *Whirlwind of Thought*, and *Sythis*; stops blinking *Phage* / *Eater of Days* | `LE-053`, `LE-054`, `LE-055` | Small surgical PR in `requirements.py` + `specificity.py` |
| **2** | **P1** *(Next Milestone)* | Build **Boardwipe Recovery Simulation Harness** matching [`BOARDWIPE_RECOVERY_EXPERIMENT.md`](BOARDWIPE_RECOVERY_EXPERIMENT.md): track persistent board engines + graveyard zone + differentiated wipe categories + paired no-wipe control + recovery-turn outcomes (`own_turns_to_recovery`) | **Critical** (Milestone Blocker) | Enables the first testable Commander boardwipe prediction across Creature, Polymorph, Noncreature Value, Ramp, and Graveyard archetypes instead of silent `TRIGGER_STUDY` late-hit counts | New `BOARDWIPE_RECOVERY_EXPERIMENT` runs + `R5` design | Aligns cleanly with Codex's current card-rules linking work |
| **3** | **P1** | Fix open `attributes.py` inspector & self-sac bugs: handle `"Flash, haste"` in `STATIC`, surface `commander_identity` color output (`["WUBRG?"]` / identity note) for *Arcane Signet* / *Command Tower*, and support `"Sacrifice this <type>"` in `signals.py`/`sacrifice.py` | **Medium** (Last Level A `FP` + Inspector Accuracy) | Closes last Level A `FP` (`LA-045`), fixes blank `colors_produced` on two top-5 EDH staples, unlocks *Seal of Cleansing* & *Seal*/*Omen* cycles | `LA-045`, `LA-007`, `LA-008`, `LA-026`, `LB-024`, `LD-026` | Independent |
| **4** | **P1** | Expand `signals.py` artifact & high-frequency staple patterns: plural `"one or more artifacts you control enter"`, `"artifact(?:s)? and/or enchantment(?:s)? you control"`, `"affinity for artifacts"`, `"tap an untapped (?:nontoken )?artifact"`, subtyped land ramp (*Nature's Lore*/*Farseek*), *Reanimate*/*Animate Dead*, *Proliferate*/*Investigate*, *Sign in Blood*/*Wheel* | **High** (`FN` Recall Gap & Wipe Recovery Setup) | Connects *Ingenious Artillerist*, *All That Glitters*, *Thought Monitor*, *Urza*, top-50 ramp/draw/reanimation staples, and graveyard recursion lines needed for wipe recovery | `LA-001..003`, `LA-012..014`, `LA-033`, `LA-039`, `LA-041..042`, `LA-064..065`, `LE-002..008`, `LE-056` | Pairs with Codex's ongoing card-rules linking |
| **5** | **P1** | Add explicit **Typed Conflict / Anti-Synergy IR** alongside Codex's ongoing discard-in-context work (*Rest in Peace* vs dies/escape, *Solemnity* vs counters, *Collector Ouphe* vs mana rocks, *Torpor Orb* vs ETBs, *Spirit of the Labyrinth* vs extra draw, *Glorious Anthem* vs *Skullclamp*) | **High** (`0/14` anti-synergy coverage today) | Surfaces concrete deck-breaking conflicts in Synergy Explorer & Advisor without false positives | `LE-035..048` (`14` currently `UNSUPPORTED`) | Builds on typed `effect`/`replacement`/`prohibition` IR |
| **6** | **P2** | Complete remaining `mechanics_lab` / `mechanics.py` rules coverage: plural `"artifact spells"` / `"artifact abilities"` restrictions (*Mishra's Workshop*, *Vedalken Engineer*), *Jegantha* generic bans, `"Attach"` `cost.tap` state (`LD-011`), CR 302.6 non-creature `sick=True`, opponent-only *Leyline of the Void* (`LD-012`), shuffle replacements (`LD-027`) | **Medium** (Rules Fidelity) | Closes remaining `ABSTAIN`s in Level B/C/D and prevents attachment/replacement bugs if sequencing expands | `LB-003/004`, `LC-033`, `LD-011`, `LD-012`, `LD-027`, `LD-029` | Independent of UI |
| **7** | **P3** | Performance & audit cleanup: remove per-call `Profile.model_validate_json` round-trip in `signals.profile()`, fix `observe()` `origin="keyword"` telemetry, balance `mechanics_labels.json` | **Low–Medium** (Latency & ML Readiness) | Faster `/analyze` & `POST /api/v1/intelligence/links` queries; cleaner benchmark labels | `PROGRESS` perf targets | Independent |

---

## 3. Concrete Next Task for Codex (After Current Discard-in-Context & Card-Rules PR)

Once Codex's active PR for **discard in context** and **card-rules linking** lands:

1. **Quick Hygiene Pass (`<1 day`, Rank 1 + `LA-045`):**
   - Extend `requirements.EVENT_SCOPE_CHANNELS` to `"noncreature"` & `"enchantment"` (closing `LE-053` and `LE-054`), generalize `specificity._LIBRARY_EXILE` negative-ETB detection to catch `"you lose the game"` / `"skip your next"` (`LE-055`), and add `"flash"` to `attributes.STATIC` (`LA-045`) — taking the expanded `N = 258` validation suite to **`0` FPs (`100%` precision)**.
2. **Primary Practical Milestone (`Rank 2` — Boardwipe Recovery Pilot):**
   - Implement a focused, non-API experimental boardwipe runner over `SequencedSimulator` / `TriggerPilot` implementing the 5-archetype experiment in [`BOARDWIPE_RECOVERY_EXPERIMENT.md`](BOARDWIPE_RECOVERY_EXPERIMENT.md):
     - Separate non-creature permanent tracking (artifacts/enchantments/planeswalkers vs. creatures/tokens) and add explicit wipe kinds (`creature_destroy`, `creature_exile`, `nonland_wipe`) plus a simple persistent graveyard zone for creature recursion (`GRAVEYARD_ENGINE`).
     - Log **per-seed pre-wipe establishment** (`established_by_W`), **`own_turns_to_recovery`** (under `REC-*` criteria, distinct from any surviving permanent triggers), and the **matched no-wipe paired control** on the same seeds.
     - Verify predictions quantitatively against the logged dev potjes collected with [`boardwipe_recovery_log_template.csv`](boardwipe_recovery_log_template.csv) before touching any live scoring weights or R5 UI slots.

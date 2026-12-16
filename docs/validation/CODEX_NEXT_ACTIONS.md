# Codex Next Actions — Prioritized Card Understanding Backlog

- **Prepared By:** Antigravity (Independent Validation)
- **Baseline Commit:** `a075093` (`main` after PR #39 targeting, PR #40 sacrifice attribution, PR #41 validation suite, PR #42 R3/R4 UI)
- **Source Evidence:** Reproducible real-Oracle probes in [`MECHANICS_ENGINE_REVIEW.md`](MECHANICS_ENGINE_REVIEW.md) and [`PR39_PR40_REVIEW.md`](PR39_PR40_REVIEW.md)
- **Alignment Constraint:** Keep production scoring formulas, Goldfish weights, and R5 stress scenarios **frozen/disconnected** until P0 and P1 items below pass independent Level A–E validation. Do **not** touch PR #32 draw-benchmark files or request private holdout answers while iterating.

---

## Prioritized Backlog Overview

Actions are ranked strictly by **(1) Severity**, **(2) Affected Card Coverage**, **(3) Potential Impact on Deck Evaluation**, and **(4) Implementation Dependencies**.

| Rank | Priority | Action | Severity | Coverage Impact | Deck Evaluation Impact | Dependencies |
| --- | --- | --- | --- | --- | --- | --- |
| **1** | **P0** *(Follow-up)* | Close remaining P0-1 edge cases from PR #40: match `"Any opponent may activate this ability."` in `opponents_only()` + fix asymmetric `"another"` (`"artifact or another creature"`) | **Medium** *(Core P0-1 6/6 FPs Resolved in PR #40)* | Symmetric / opponent-activatable & asymmetric-another sacrifice outlets (*Diabolic Edict*/*Innocent Blood*/*Excavation* already fixed cleanly) | Closes remaining sacrifice actor edge cases (`LA-057`, `LA-061`, `LB-048`, `LE-050`) | None (small patch in `sacrifice.py`) |
| **2** | **P0** | Close non-sacrifice `SUPPLY_RULES` / `OTHER` leaks: replacement doublers (`"instead"`), `"or <action>"` disjuncts, bare `\blifelink\b`, opponent-triggered `OTHER` wipes (*Consecrated Sphinx*), and *Shark Typhoon* self-cycling | **Critical** (High-FP + High-FN) | Thousands of staples (*Archive*, *Teferi's Insight*, *Angel of Vitality*, *Cairn Wanderer*, *Consecrated Sphinx*, *Waste Not*, *Shark Typhoon*) | Removes blatant false `draw`/`life_gain`/`counter`/`cycling` synergy links and stops opponent-triggered card advantage engines from vanishing | Depends on #1 style clause hygiene; prereq to P1 IR work |
| **3** | **P0** | Fix `mechanics_lab` mana correctness & PR #39 `enter()` parity: exact payment-order solver across multi-step plays + add `"planeswalker"` / `"battle"` to `enter()` + normalize `board.identity` casing + enforce `unknown` safety on `pay_printed_mana` | **Critical** (Rules Error + Unsafe Bypass) | All multi-color mana pools (`GU`, `BBRCC`), mixed restricted/unrestricted pools, Planeswalkers/Battles in `enter()`, and additional-cost spells | Prevents false illegality crashes in future sequenced simulations, fixes `LC-040`/`LC-041`/`LC-044`, and stops `pay_printed_mana` from skipping costs | None (contained in `mechanics_lab.py`) |
| **4** | **P1** | Replace board-wide `if any(p.face.unknown)` lockout with clause-influence classification (`benign` / `local` / `global_modifier`) | **High** (Coverage Bottleneck) | Unlocks **1,097** partially parsed mana faces + lands with reminder text (`Forest`, *Birds of Paradise*, *Adarkar Wastes*, *Shuko*) beyond current **1.07%** ceiling | Essential before simulating real decks or R5 scenarios; otherwise almost zero non-synthetic boards can run | Unblocks #5, #6, #7 across real cards |
| **5** | **P1** | Unify Equip / reminder text stripping & multi-face support (`split`, `adventure`, `aftermath`, `room` + `back_face_signals` in `strategy.py`) | **High** (Bugs across PR #23/#30/#33) | All reminder-text Equipment (*Shuko*, *Swiftfoot Boots*), basic/shock lands in `mechanics.py`, and ~1,000+ split/adventure/aftermath faces | Fixes missing *Deploy*, *Stomp*, *Memory*, and broken `equipment_probe` vs `mechanics.py` parity | Best paired with #4 |
| **6** | **P1** | Extend `strategy.py` & `signals.py` toward Typed Effect & Constraint IR (`cast` vs `land` ETB, self-only vs universal triggers, downside vs payoff, anti-synergy conflict edges) | **High** (Architectural) | Eliminates inverted *Necropotence* links, *Seat of the Synod*→*Jhoira*, *Ephemerate*→*Leveler*, and unlocks cEDH (`3/100` links) + anti-synergies | Biggest leap in user-visible Strategy & Synergy Explorer trust; eliminates nonsensical deck links | Depends on #2 & #5 |
| **7** | **P2** | Fix `attributes.py` inspector bugs (`ANY_COLOR` identity suffix on *Arcane Signet*/*Command Tower*, `"Flash, haste"` sickness check, pain-land conditions) & *Seal of Cleansing* (`enchantment` self-sac) | **Medium** (UX Accuracy) | Hundreds of Commander mana rocks/lands + haste/flash creatures + *Seal*/*Omen* cycles | Fixes empty `colors_produced` and false summoning-sickness warnings in Card Inspector | Independent (small PR) |
| **8** | **P2** | Expand `SPENDING` restrictions, generic prohibitions (*Jegantha*), `CR 302.6` non-creature `sick=True` tracking, targeted replacements & `use_permanent()` stack parity (`LD-038`), & `activate()` `attached_to` state-clobber fix | **Medium** (Rules Fidelity) | Restricted rocks/lands (*Mishra's Workshop*, *Vedalken Engineer*, *Pillar of the Paruns*, *Delighted Halfling*) + *Leyline*/*Kalitas*/*Blightsteel* replacements + *Skullclamp* triggers | Required before adding animated lands/Vehicles, death listeners (*Blood Artist*), and cemetery-hate stress tests (R5) | Depends on #3 & #4 |
| **9** | **P2** | Expand high-impact missing mechanics in `signals.py` (`subtyped` land ramp *Nature's Lore*/*Farseek*, *Reanimate*/*Animate Dead* wording, keyword actions *Investigate*/*Proliferate*/*Connive*, target-player/symmetrical draw *Sign in Blood*/*Wheel*, token+clamp) | **Medium** (Recall Gap) | Top 100 Commander staples across nearly every deck archetype | Fixes major `Limited Detected Support` false-negatives on staple ramp, reanimation, and draw | Depends on #2 & #6 |
| **10** | **P3** | Performance & audit cleanup: eliminate per-hit `Profile.model_validate_json` round-trip in `signals.profile()`, fix `observe()` `origin="keyword"` bug, balance `mechanics_labels.json`, and fix `mechanics_lab` `activate` multi-pass SBAs | **Low–Medium** (Cleanliness & Speed) | 30–50% faster cached `profile()` batching; clean telemetry in `mechanics_audit.json` | Smooths UI link pagination latency and stabilizes benchmark metrics before ML comparison | Independent |

---

## Detailed Specifications & Acceptance Criteria

### P0-1: Sacrifice Actor Leakage (Mostly Resolved in PR #40 — Remaining Follow-Ups)
- **Resolved in PR #40 (`a96eda8`):** `signals.py` now limits sacrifice link emission strictly to `choice.actor == "controller"`, `mechanics.py` checks `choice.actor == "controller"`, and `sacrifice.opponents_only()` detects `"Only your opponents may activate this ability."` (`LA-028..031`, `LB-026`, `LE-025` all flipped `FP → TN`).
- **Remaining Follow-Ups in [`engine/app/card_intel/sacrifice.py`](../../engine/app/card_intel/sacrifice.py):**
  1. Broaden `opponents_only()` to also catch `"Any opponent may activate (?:this ability|...)"` (missing literal word `"only"`, currently emitting controller `sacrifice_creature` + `creature_token: uses` + `activation_cost`).
  2. Fix asymmetric `another` in `sacrifice.py#L44` (`"Sacrifice an artifact or another creature: Draw a card."`).
- **Acceptance Target:** Validation cases `LA-057`, `LA-061`, `LB-048`, and `LE-050` turn green with zero regressions.

### P0-2: Eliminate Silent Replacement, Mention, and `OTHER` Bugs in `signals.py`
- **Where:** [`engine/app/card_intel/signals.py`](../../engine/app/card_intel/signals.py)
- **What to change:**
  1. **Replacement Guard:** Check `\binstead\b` (not only `"instead of"`) and `"would (?:be drawn|draw|gain|create|be put|die)"` so *Alhammarret's Archive*, *Teferi's Ageless Insight*, *Thought Reflection*, *Angel of Vitality*, *Hardened Scales*, *Parallel Lives*, and *Anointed Procession* emit `replacement`/`multiplier` metadata — **never** `draw: provides` or `life_gain: provides`.
  2. **Keyword vs Mention (`\blifelink\b`):** Only award `life_gain: provides` from `"lifelink"` when it is an intrinsic keyword ability line on the card (just like `"defender"` on line 284), **not** when mentioned inside ability text on *Cairn Wanderer*, *Majestic Myriarch*, or *Soulflayer* (`keywords` field also confirms intrinsic lifelink cleanly).
  3. **Fix `OTHER` Clause Splitting & Opponent Triggers:** Separate the **trigger/condition clause** (`Whenever <other_player_event>, <controller_effect>`) from the **effect clause** before filtering opponent actions, AND block disjunctive `or <action>` inside opponent punisher clauses (`unless they pay {2} or draw a card` / `or put a +1/+1 counter`).
  4. **Self-Cycling Bug:** Fix `DEMAND["cycling"]` (`r"\byou cycle\b"`) so `"When you cycle [Cardname]"` (*Shark Typhoon*) never matches as a payoff for cycling other cards (*Astral Slide* / *Drake Haven* say *"Whenever you cycle or discard a card"*).
- **Acceptance Target:** *Consecrated Sphinx* emits `draw: provides`; *Alhammarret's Archive*, *Angel of Vitality*, *Cairn Wanderer*, and `"unless they pay {2} or draw"` emit **0** false `provides` signals; `jace_polymorph` drops false `('Lonely Sandbar', 'Shark Typhoon', 'cycling')`.

### P0-3: Exact Mana Window Payment Solver, `enter()` Types, Identity Normalization & Safety Parity
- **Where:** [`engine/app/simulator/mechanics_lab.py`](../../engine/app/simulator/mechanics_lab.py)
- **What to change:**
  1. Normalize `board.identity` in `Board` / `generated()` (`identity.upper()` or reject invalid lowercase).
  2. Implement a small backtracking / bipartite matching planner (or candidate solver for multi-step action plans) so neither unrestricted `pool="GU"` (`{1}` + `{G}`), `pool="BBRCC"` (*Afflict* + *Dreadbore*), nor mixed `restricted=[U:creature] + pool="CC"` (`Gingerbrute {1}` + `Delver {U}`) falsely fails when a valid legal assignment exists.
  3. Add `"planeswalker"` and `"battle"` to the legal permanent kinds accepted by `mechanics_lab.enter()` (currently rejected as `"Expected permanent"` despite PR #39 `targeting.PERMANENTS` including both).
  4. Enforce `face.unknown` / `board.objects[*].face.unknown` checks inside `pay_printed_mana()` (or require explicit clause-safe status per #4) so spells with mandatory additional costs (*Deadly Dispute*) and tax permanents (*Thalia*) cannot bypass safety guards.
  5. Fix latent clobber in `activate()` line 170 (`replace(objects[source], attached_to=target)` instead of `replace(obj, ...)`), track CR 302.6 `sick=True` on all entering permanents (checking `"creature" in obj.kinds` at activation time), and replace `tapped=any(a.kind == "entry")` with explicit `isinstance(a.effect, EntersTapped)`.
- **Acceptance Target:** Multi-action payment cases (`LC-044`), `enter()` Planeswalker/Battle (`LC-040`/`LC-041`), and lowercase identity check turn from `FN`/`Bug` to `TP`.

### P1-4 & P1-5: Clause-Influence Safety Classification + Reminder-Text & Multi-Face Parity
- **Where:** [`engine/app/card_intel/mechanics.py`](../../engine/app/card_intel/mechanics.py), [`engine/app/simulator/mechanics_lab.py`](../../engine/app/simulator/mechanics_lab.py), [`engine/app/card_intel/signals.py`](../../engine/app/card_intel/signals.py), [`engine/app/card_intel/strategy.py`](../../engine/app/card_intel/strategy.py)
- **What to change:**
  1. Strip reminder text uniformly before line matching in `mechanics.py` (unlocking Scryfall basic lands `({T}: Add {G}.)`, Shocklands, *Shuko*, and *Swiftfoot Boots*), while keeping raw text in `evidence`.
  2. Partition unparsed lines in `mechanics.py` into **benign self-keywords** (`Flying`, `Trample`, `Haste`, etc.), **local unmodeled activated/triggered lines** (block that ability, not other permanents), and **board-global modifiers/replacements/taxes** (keep board locked). This breaks the **1.07%** `mechanics_lab` ceiling safely without losing soundness.
  3. Expand `extract_profile()` in `signals.py:215` to handle `split`, `adventure`, `aftermath`, `room`, and `flip` layouts with clean face boundaries, and surface relevant back-face signals in `strategy.py` only with explicit face/cast semantics.

### P1-6: Typed Effect & Constraint IR for Synergy & Anti-Synergy
- **Where:** Next architecture PR across [`engine/app/card_intel/signals.py`](../../engine/app/card_intel/signals.py) & [`engine/app/card_intel/strategy.py`](../../engine/app/card_intel/strategy.py)
- **Core Rule:** Replace un-typed string `(channel, provides|uses)` joins for complex mechanics with typed records distinguishing:
  - **Cast Spell vs Permanent ETB vs In Play** (stops *Seat of the Synod* linking to *Jhoira* / *Sai*; prepares *Urza's Saga* vs *Artifacts*).
  - **Direct Effect vs Downside/Cost vs Replacement vs Prohibition** (stops *Gamble* → *Necropotence*; identifies *Rest in Peace* conflicts with *Blood Artist*, *Solemnity* conflicts with *Hardened Scales*, *Torpor Orb* conflicts with *Mulldrifter*, *Collector Ouphe* conflicts with *Sol Ring*, *Spirit of the Labyrinth* conflicts with *Rhystic Study*).
  - **Beneficial ETB vs Catastrophic Negative ETB** (stops *Ephemerate* → *Leveler*).

---

## Explicit Calibration & Process Guardrails

1. **Freeze Live Scoring (`formula_version: "2.0.0"`) & R5:** Do not modify pillar weights, `GoldfishSimulator` payoff logic, or R5 scenarios until P0 and P1 land cleanly and pass the independent Level A–E suite.
2. **Preserve PR #32 Blinding:** Continue keeping `draw_study.py --score` unrun until Reviewer 2 submits independent labels and consensus `answers.csv` is frozen.
3. **Never Overfit on Regression Examples:** Check generalized rules across unseen Scryfall classes before proposing fixes, and request an independent **held-out evaluation run** from Antigravity once a major milestone candidate is frozen on a branch.

# Independent Validation Audit: Merged PR #39 & PR #40

- **Audited Commit (`main`):** `a075093` (includes PR #39 [`bb18c5c`](../../engine/app/card_intel/targeting.py) and PR #40 [`a96eda8`](../../engine/app/card_intel/sacrifice.py))
- **Previous Review Baseline:** [`MECHANICS_ENGINE_REVIEW.md`](MECHANICS_ENGINE_REVIEW.md) (`e3ea727`) & `38caacd` (`N = 204` validation baseline)
- **Exclusions & Governance:** PR #32 draw-benchmark predictions remain strictly unread, private holdout cards/answers untouched outside Git (`SHA-256: 36ba3ef5...`), and no production code under `engine/app/` was modified.

---

## 1. Objective Validation Delta (`38caacd` → `a075093`, Original `N = 204` Cases)

Re-running `.venv/bin/python -m benchmarks.validation.runner --summary --check-baseline` immediately after merging PR #39 & PR #40 (before adding new test cases) measured:

| Metric | `38caacd` (Before PR #39/#40) | `a075093` (After PR #39/#40) | Delta |
| --- | ---: | ---: | ---: |
| **True Positives (`TP`)** | `57` | `57` | `0` |
| **False Positives (`FP`)** | `24` | `18` | **`-6`** |
| **True Negatives (`TN`)** | `48` | `54` | **`+6`** |
| **False Negatives (`FN`)** | `32` | `32` | `0` |
| **Abstentions (`ABSTAIN`)** | `22 (+19/-3)` | `22 (+19/-3)` | `0` |
| **Precision** | `70.4%` | **`76.0%`** | **`+5.6pp`** |
| **Attempted Accuracy** | `65.2%` | **`68.9%`** | **`+3.7pp`** |

All six transitions (`FP → TN`) came cleanly from **PR #40** with **zero regressions** on passing tests:
1. `LA-028`: *Diabolic Edict* (`target_player`) no longer emits controller `sacrifice_creature` / `creature_token: uses`.
2. `LA-029`: *Innocent Blood* (`each_player`) no longer emits controller sacrifice outlet signals.
3. `LA-030`: *Excavation* (`any_player`) no longer projects unconditionally as a controller land sacrifice outlet.
4. `LA-031`: `"Only your opponents may activate this ability."` no longer emits controller signals.
5. `LB-026`: `review_sacrifices` classifies `"Only your opponents may activate"` as `actor="opponents_only"` instead of `controller`.
6. `LE-025`: `Avenger of Zendikar` + *Diabolic Edict* emits `[]` links instead of a false `creature_token` link.

After expanding the public development corpus to **`N = 244`** cases (covering PR #39 targeting, resolution recheck, cleanup/SBA, and PR #40 edge cases), updated baseline metrics at `a075093` are **`TP=71, FP=21, TN=72, FN=36, ABSTAIN=23 (+20/-3), UNSUPPORTED=21`** (`Precision = 77.2%`, `Strict Recall = 55.9%`, `Supported Recall = 66.4%`, `Attempted Coverage = 82.0%`, `Attempted Accuracy = 71.5%`).

---

## 2. Audit of PR #40 — Explicit Controller Sacrifice Attribution

### Verified Fixes
- [`signals.py`](../../engine/app/card_intel/signals.py) now emits ordinary `sacrifice_<kind>: provides` and `<kind>_token: uses` signals strictly when `choice.actor == "controller"`, while keeping structured `target_player`, `each_player`, `any_player`, and `opponents_only` records visible in `profile.sacrifice_choices` (verified on *Diabolic Edict*, *Innocent Blood*, *Gravelighter*, *Excavation*; `LA-056`, `LA-059`, `LA-060`, `LE-049`).
- [`sacrifice.py`](../../engine/app/card_intel/sacrifice.py) adds explicit `actor="opponents_only"` and [`signals.py`](../../engine/app/card_intel/signals.py) skips lines matching `opponents_only(lower)` early so `"Only your opponents may activate this ability."` supplies neither sacrifice outlets nor draw/life gain to the controller (`LA-058`, `LB-049`).
- [`mechanics.py`](../../engine/app/card_intel/mechanics.py) requires `choice.actor == "controller"` in `activation_cost()`.
- [`frontend/src/types/api.ts`](../../frontend/src/types/api.ts) synced `actor` union with `"opponents_only"`.

### Open Issues & Tradeoffs Observed
1. **Implementation Bug — `"Any opponent may activate this ability."` (`sacrifice.py`):**
   - `opponents_only()` requires `\bonly (?:(?:your |an )?opponents?) (?:may|can) activate\b`. When phrasing omits `"only"` (e.g., `"{1}{B}, Sacrifice a creature: Draw a card. Any opponent may activate this ability."`), `parse_sacrifice` still returns `actor="controller"`, and `signals.py` emits controller `sacrifice_creature: provides` and `creature_token: uses` (`LA-057`, `LB-048`, `LE-050`). Notice *Xantcha, Sleeper Agent* uses `"Any player may activate this ability"` without sacrifice; generalizing `opponents_only()` to catch `"Any opponent may activate this ability"` closes the controller bypass cleanly.
2. **Implementation Bug — Asymmetric `another` Alternative Costs (`sacrifice.py`):**
   - `"Sacrifice an artifact or another creature: Draw a card."` still falls into `unparsed_sacrifices` (`LA-061`) because the second group in `sacrifice.py` requires an article before `<first>` rather than `"another"` on only one side.
3. **Intentional Conservative Tradeoff — Shared `any_player` Outlets:**
   - As documented in PR #40, *Excavation* (`any_player`) emits zero automatic graph links (`[]` with *Avenger of Zendikar*), preserving precision at the cost of recalling shared table outlets only in structured profile metadata (`sacrifice_choices`).

---

## 3. Audit of PR #39 — Single-Target Spells, Recheck & Cleanup (`targeting.py`, `spells.py`, `spell_lab.py`)

### Verified Strengths & Rules Conformance
- **Single-Target Compilation & Fail-Closed Discipline (`compile_spell`):** Cleanly compiles single-target Scryfall spells across all 6 target categories and dual `or` types plus `nonland permanent` / `nonartifact creature` (*Dreadbore*, *Hero's Downfall*, *Boomerang*, *Disenchant*, *Aura Blast*, *Disperse*, *Final Vengeance*, *Bone Splinters*, *Afflict*, *Defiant Strike*, *Disfigure*, *Unsummon*, *Demystify*, *Altar's Light*, *Naturalize*, *Angelic Edict*, *Demon's Grasp*, *Bewilder*, *Brute Force*, *Craterize*; `LB-037`–`LB-041`), while safely abstaining (`None`) on unsupported qualifiers, modal choices, regeneration clauses, or extra instructions (*Doom Blade*, *Swords to Plowshares*, *Path to Exile*, *Beast Within*, *Despark*, *Abrade*, *Krosan Grip*, *Bone Shards*, *Spark Harvest*, *Bitter Triumph*, *Terminate*; `LB-042`–`LB-047`).
- **Resolution Target Recheck & Slot Reuse (`Aimed.legal`, CR 400.7 & 608.2b):** Sacrificing the target creature in response fizzles *Afflict* (`events=('illegal_target',)`), suppressing its trailing cantrip draw (`LD-031`). Replacing the same UID slot with a new creature incarnation makes *Boomerang* fizzle cleanly (`LD-032`). Casting *Bone Splinters* targeting a creature and sacrificing that same creature legally pays the cost at `601.2h` without mana refund before fizzling (`LD-033`).
- **Temporary Modifier Stacking & Cleanup SBAs (CR 514.2 & 704.5f):** Opposing buffs stack cumulatively under LIFO (`-2/-2` then `+2/+2` keeps Bear alive; reverse order kills in `check_toughness` SBA before buff resolves), `next_turn()` refuses to advance until `cleanup()` clears temporary modifiers (`LC-042`), and `cleanup()` triggers `Skullclamp` zero-toughness death draws on expiration (`LD-034`, `LD-035`).

### Open Bugs & Limitations Observed
1. **Implementation Bug — `mechanics_lab.enter()` Rejects `Planeswalker` and `Battle` ([`mechanics_lab.py:40`](../../engine/app/simulator/mechanics_lab.py#L40)):**
   - *Expected (CR 110.1 / [`targeting.py`](../../engine/app/card_intel/targeting.py))*: PR #39 defines `PERMANENTS = ("artifact", "battle", "creature", "enchantment", "land", "planeswalker")` and compiles *Dreadbore* / *Hero's Downfall* / *Boomerang* targeting them.
   - *Observed:* Calling `enter(Board({}), "pw", describe({"name": "Vanilla Planeswalker", "type_line": "Legendary Planeswalker — Jace"})[0])` or `"Battle — Siege"` raises `ValueError: Expected permanent` because `enter()` still checks `{"artifact", "creature", "land", "enchantment"}` (`LC-040`, `LC-041`). `target_replay.py` masked this bug because its synthetic fixture helper bypassed `enter()` and instantiated `Permanent(...)` directly.
2. **Shared Underlying Bug — `_pay()` FIFO Mana Burn on Targeted Spells ([`mechanics_lab.py:58-88`](../../engine/app/simulator/mechanics_lab.py#L58-L88)):**
   - *Expected (CR 118.3):* From `pool="BBRCC"`, casting *Afflict* (`{2}{B}`, resolved) then *Dreadbore* (`{B}{R}`, sorcery) in one main phase uses `C, C, B` then `B, R`.
   - *Observed:* Fails on *Dreadbore* with `ValueError: Missing required mana type` because `_pay` consumes `B` and `R` to pay `{2}` generic on *Afflict*, whereas reordering the identical multiset to `pool="CCBBR"` succeeds cleanly (`LC-044`).
3. **Intentional Limitation / Stack Inconsistency — `use_permanent()` Bypasses Trigger Stacking ([`spell_lab.py:231-237`](../../engine/app/simulator/spell_lab.py#L231-L237)):**
   - Sacrificing a *Skullclamp*-equipped Bear to pay `Bone Splinters` via `cast()` queues `Draw(2)` on `state.stack` cleanly (`draws=0` until `resolve`). Sacrificing the identical Bear to pay `Ashnod`-style activation via `use_permanent()` executes atomic `activate()`, immediately drawing 2 cards (`stack=()`, `draws=2`) instead of putting `Draw(2)` on `state.stack` (`LD-038`). Documented as requiring an empty stack, yet diverges from CR 603.3 when chained with *Skullclamp* / death triggers.
4. **Intentional Limitation — Single-Controller & Battlefield `exile_instead` Scope ([`SPELL_LAB.md`](../../engine/benchmarks/SPELL_LAB.md)):**
   - *Boomerang* still returns to hand (`LD-036`) while *Disenchant* exiles destroyed permanents (`LD-037`) and keeps cast instants/sorceries in graveyard — matching documented battlefield-departure scope. No protection, hexproof, indestructibility, ward, combat damage, or opponent control.

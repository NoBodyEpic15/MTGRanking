# Boardwipe Recovery Experiment Design (`8c667a0`)

- **Goal:** Predict **whether** and **within how many own turns** different Commander archetypes rebuild a functioning threat/engine after a boardwipe, and explain the prediction transparently from modeled deck structure — **distinct from slow or screwed starts**.
- **Prerequisite Alignment:** Follows completion of Codex's current discard-in-context / card-rules linking work and the `PR #51` cast-only land / `LA-045` hygiene fixes ([`CODEX_NEXT_ACTIONS.md`](CODEX_NEXT_ACTIONS.md)). Live `/analyze` scoring (`formula_version: "2.0.0"`) stays disconnected during offline validation.

---

## 1. Benchmark Strategy Panel (5 Archetypes)

To test fundamentally different wipe vulnerabilities and recovery pathways (not only creature combat), evaluate **5 core strategies**:

| Archetype Key | Strategy Profile | Primary Repo / Reference Decks | Why Distinct Under Boardwipes |
| --- | --- | --- | --- |
| `creature_gowide` | Creature Combat / Tribal Go-Wide | [`precon_simic_base.txt`](../../engine/benchmarks/decks/precon_simic_base.txt) (*Hakbal of the Surging Soul*), [`high_power_kumena.txt`](../../engine/benchmarks/decks/high_power_kumena.txt) (*Kumena*), Taw *Raining Cats and Dogs* | Heavy creature-board commitment; creature wipes clear primary pressure + commander, requiring hand refill, protection, or recast + lords. |
| `polymorph_cheat` | Polymorph / Cheat-into-Play | [`jace_polymorph_base.txt`](../../engine/benchmarks/decks/jace_polymorph_base.txt) (*Jace, Multiverse Architect*) | Noncreature token makers / planeswalker fodder often survive creature wipes; exile wipes remove rare cheated payoffs permanently unless re-polymorphed. |
| `noncreature_engine` | Noncreature Value / Spellslinger | [`cedh_blue_farm_base.txt`](../../engine/benchmarks/decks/cedh_blue_farm_base.txt) (*Tymna & Kraum*), Taw *Quick Draw* | Artifact rocks and enchantment/instant-sorcery engines largely shrug off creature-only *Wrath*s, but fold to `nonland_wipe` (*Farewell* / *Austere Command* / *Vandalblast*). |
| `big_mana_ramp` | Landfall / Big-Mana Ramp | Reference *Aesi / Tatyova / World Shaper* or Taw ramp-landfall archetype | Lands survive almost every wipe (`CR 400`), letting ramp decks recast high-tax commanders and 6+ MV threats rapidly if hand velocity exists. |
| `graveyard_recursion` | Graveyard Engine / Aristocrats | `GRAVEYARD_ENGINE_LENS` commanders (*Meren of Clan Nel Toth*, *Muldrotha, the Gravetide*, *Teval*) | *Destroy* wipes stock the graveyard for cheap recursion (`Reanimate`, *Meren* end-step, *Muldrotha* replay), whereas *exile* wipes (*Farewell*, *Sunfall*) sever recovery completely. |

---

## 2. Pre-Registered Recovery Definitions (`REC-*`)

Simply playing a land, passing with a lone mana dork, or having an unequipped passive trigger fire (noted as a defect in [`TRIGGER_STUDY.md`](../../engine/benchmarks/TRIGGER_STUDY.md)) **does not count as recovery**. Recovery requires meeting the strategy's objective threshold after wipe resolution:

| Criterion ID | Archetype | Pre-Registered Recovery Threshold (Must Hold at End of Own Turn) | Non-Recovery Examples (Explicitly Excluded) |
| --- | --- | --- | --- |
| `REC-CREATURE` | `creature_gowide` | At least **`2` non-mana attacking creatures** (or commander + `>= 1` non-mana threat/lord) AND total printed board power `>= 6` (or active combat/token engine). | Playing 1 land + 1 mana dork (*Llanowar Elves*). |
| `REC-POLYMORPH` | `polymorph_cheat` | At least **`1` cheated/cast high-CMC payoff** (`CMC >= 6`, `role == "payoff"`) on board **OR** commander / Polymorph enabler live alongside `>= 1` token/fodder creature ready for next turn. | Only a mana rock surviving with empty hand. |
| `REC-NONCREATURE` | `noncreature_engine` | At least **`1` active card-advantage or wincon engine** (commander or persistent draw/combo enchantment/artifact) on board **plus** enough untapped/available mana to cast an interactive/engine spell (`>= 2` cards in hand or active draw trigger). | Only tapped mana rocks on empty hand. |
| `REC-RAMP` | `big_mana_ramp` | Commander **or** primary ramp/landfall payoff (`CMC >= 5` or `role == "payoff"`) established on board backed by `>= 6` mana sources. | Playing a basic land and a *Rampant Growth* with zero payoff or engine. |
| `REC-GRAVEYARD` | `graveyard_recursion` | Recursion commander/engine (*Meren*, *Muldrotha*, *Underworld Breach*, recursion enchantment) active on board **and** at least **`1` creature/permanent returned from graveyard** (or `>= 2` engine pieces deployed post-wipe). | Exiled graveyard with zero active recursion permanents. |

---

## 3. Experimental Design, Wipe Variants & Control Scenario

### 3.1 Wipe Scenarios (Sweep Variants)
Run independent experiments per wipe class on turn `W` (end of turn `W` / before own turn `W + 1`):
- **Primary Timing:** `W = 5` (standard midgame EDH sweeper timing, aligned with `TRIGGER_STUDY.md`).
- **Timing Sensitivity:** `W = 4` (high-power / fast pods) and `W = 6` (battlecruiser / precon pods).
- **Primary Wipe Classes:**
  1. `creature_destroy` (*Wrath of God* / *Blasphemous Act* style): destroys all creatures + commanders (to Command Zone +2 tax) + creature tokens → creatures hit graveyard; noncreature artifacts/enchantments/planeswalkers & lands stay.
  2. `creature_exile` (*Farewell [creatures]* / *Sunfall* / *Toxic Deluge* fallback): exiles all creatures instead of graveyard (blocks graveyard recursion & death triggers).
  3. `nonland_wipe` (*Farewell* / *Cleansing Nova* artifact+enchantment / *Planar Cleansing*): clears nonland permanents (tests artifact/enchantment & noncreature engines alongside creatures).

### 3.2 Measurement & Pre-Wipe Conditioning
- **Primary Endpoint — `own_turns_to_recovery`:** Number of controller's **own turns** strictly after the wipe until `REC-*` is first satisfied (`0..H`, horizon `H = 6` turns after `W`, i.e., `T_max = 11` when `W = 5`):
  - **`0` turns:** Wipe prevented (counterspell/protection) OR deck's surviving board *already* satisfies `REC-*` immediately after resolution (e.g., `noncreature_engine` after `creature_destroy`).
  - **`k` turns (`1 <= k <= 6`):** Controller satisfies `REC-*` by the end of their `k`-th rebuild turn (`W + k`).
  - **Right-censored (`censored = true`):** `REC-*` is not reached within `W + 6` turns (or game ends early in table/live logs). Never impute a fake turn count (`e.g. 99` or `horizon`) into conditional means.
- **Conditioning (`established_by_W`):** Split seeds into:
  1. **Established cohort (`established_by_W == true`):** Board already satisfied `REC-*` (or had commander + `>= 1` engine/threat) immediately before turn `W`. **All headline recovery curves & medians are reported on this cohort.**
  2. **Unestablished cohort (`established_by_W == false`):** Reported separately (`pct_unestablished_at_W`), preventing slow starts / mana screw from masquerading as wipe fragility.
- **Reported Statistics:** Kaplan–Meier cumulative recovery rate at `W+0`, `W+1`, `W+2`, `W+3`, `W+4`, `W+6` with **95% Wilson confidence intervals**, conditional median recovery turn, `pct_unestablished_at_W`, and `pct_censored`.

### 3.3 Paired No-Wipe Control Scenario (`wipes=()` vs. `wipes=(W,)`)
To separate genuine wipe impact from a slow curve or mana drought:
1. Run **identical seeded deck streams** (`N >= 1,000` paired seeds per deck) under **Control (`wipes=()`)** and **Wipe (`wipes=(W,)`)** — matching `GoldfishSimulator` / `SequencedSimulator`'s matched random-stream rule.
2. On the `established_by_W == true` sub-cohort (identical pre-wipe history up to end of turn `W`), measure:
   - **Control Baseline Trajectory (`ctrl`):** % of established seeds maintaining `REC-*` and average threat/engine count at turns `W+1..W+4` without interruption.
   - **Causal Disruption Gap (`wipe_recovery_gap`):** Difference in active engine/threat probability at `W+1..W+4` (`ctrl_active(W+k) - wipe_recovered(W+k)`) and net **extra turns lost** relative to the uninterrupted control (e.g., *does a slow deck take 3 turns just to cast a 6-drop anyway, or did the wipe set it back 3 extra turns?*).

---

## 4. Current Simulator Capability Audit (`8c667a0`)

| Capability Needed for Boardwipe Recovery | Current Status on `main` (`8c667a0`) | Where Implemented / Exact Gap |
| --- | --- | --- |
| **Paired Seeded Monte Carlo Streams** | **READY** | [`SequencedSimulator`](../../engine/app/simulator/sequencing.py#L234) (`Pilot`, `Stress(wipes=...)`) & `TriggerPilot` share identical deterministic RNG stream pre-wipe (`trigger_study.py`). |
| **Commander Tax (`+2` per recast) & Pip Matching** | **READY** | `Pilot.casts` tracks prior casts (`tax = 2 * casts`), `match_sources` / `reserve()` allocate colored pips before generic/tax costs. |
| **Post-Wipe Turn Loop & Basic Creature Clearing** | **PARTIAL** | `Pilot.disrupt(wipe=True)` clears `self.board` (creatures + commander) and `TriggerPilot.tokens = 0`, allowing later draws/casts (`T_max <= 30` in `Config`). |
| **Single-Target Removal Protection (`hexproof`)** | **PARTIAL** | `Pilot.interact("protection")` saves vs `wipe=False`, **explicitly bypassed** when `wipe=True` (`table.py:57`), and **zero counterspells** (`"counter target spell"`) or indestructible/phase-out wipe saves (*Heroic Intervention*, *Teferi's Protection*, *Fierce Guardianship*) exist in `adapter.py`/`Pilot`. |
| **Mana Rock & Noncreature Permanent Wipes** | **MISSING** | Mana rocks/dorks enter `Pilot.sources` (`str` list) or `TriggerPilot.permanents` (`triggers.py:336`). `disrupt(wipe=True)` **never removes mana rocks**, **never removes `TriggerPilot.permanents`**, and cannot distinguish `creature_destroy` vs `nonland_wipe`! |
| **Graveyard Zone, Exile Replacement & Recursion** | **MISSING** | `Pilot` has **no `graveyard` or `exile` list** (`self.board.clear()` vanishes objects). *Reanimate*, *Meren*, *Muldrotha*, and *Underworld Breach* cannot see creatures destroyed by a *Wrath*, nor distinguish `creature_destroy` from `creature_exile`. |
| **Death / LTB Wipe Triggers & Board Draw Engines** | **MISSING** | `TriggerPilot` tracks cast/ETB/landfall only (`triggers.py`). *Blood Artist*, *Skullclamp*, *Midnight Reaper*, *Rhystic Study*, and *The One Ring* never trigger during wipes or generate persistent per-turn draws in `Pilot`. |
| **Strategy-Specific Recovery State (`REC-*`)** | **MISSING** | `Pilot` only records scalar *first* turns (`self.first`, `self.payoff`, `self.recast`), never evaluating whether a threat + engine threshold `REC-*` holds before `W` or is re-achieved after `W`. (`recast` stays `0` if commander survives!) |
| **Hold-Back / Anti-Overextension Policy** | **MISSING** | `Pilot` greedily casts every affordable card each turn; cannot model sandbagging threats or holding mana up after turn 4. |
| **Multiplayer Table Elimination / Game Clock** | **EXPERIMENTAL ONLY** | [`table.py`](../../engine/app/simulator/table.py) approximates 4-seat combat pressure & wipes (`rounds=16`), without noncreature engines, stack, blocking, or commander damage (`table.py:98` / `V2.md`). |

**Summary Verdict:** `SequencedSimulator` + `TriggerPilot` already provide the right paired-seed, commander-tax, color-matched foundation, **but cannot yet validly score `boardwipe_recovery`** without adding: (1) distinct permanent lists (`creatures`, `artifacts_enchantments`, `graveyard`, `exile`), (2) `creature_destroy` vs `creature_exile` vs `nonland_wipe` modes, (3) counter/indestructible/phase-out protection flags, (4) basic death/draw engine rules, and (5) `established_by_W` + `own_turns_to_recovery` evaluation under paired no-wipe controls.

---

## 5. Verified Current `SequencedSimulator` Baseline (`cb685dd`)

Reproducible read-only proxy run via [`boardwipe_eval.py`](../../engine/benchmarks/validation/boardwipe_eval.py):

```sh
cd engine
.venv/bin/python -m benchmarks.validation.boardwipe_eval baseline-sim --iterations 400 --seed 61703
```

> **Proxy Only (`unmeasured_in_current_sim=true`):** Uses current creature/commander board proxy only; ignores noncreature engines, graveyard recursion, rock sweeps, and counter/indestructible protection.

| Deck | Archetype | Established @ T5 | Unest. | Commander Recast | T6 Mana (Ctrl / Wipe) | Proxy Median (Ctrl / Wipe) | Proxy Wipe KM W+1 / W+2 / W+4 | Gap @ W+2 (Ctrl - Wipe) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| `precon_simic_base` | `creature_gowide` | 380/400 | 5.0% | 94.7% | 5.41 / 5.41 | 0 / 1 | 58.2% / 91.6% / 98.7% | +8.4pp |
| `jace_polymorph_base` | `polymorph_cheat` | 6/400 | 98.5% | 33.3% | 6.42 / 6.19 | 0 / 5 | 16.7% / 16.7% / 33.3% | +83.3pp |
| `cedh_blue_farm_base` | `noncreature_engine` | 370/400 | 7.5% | 97.8% | 5.64 / 5.64 | 0 / 1 | 77.8% / 87.0% / 95.1% | +13.0pp |

What this baseline empirically proves:
1. **`jace_polymorph_base` invisibility:** Shows `98.5%` unestablished before turn 5 (`6/400`) because `Pilot` only sees creatures/commanders, not noncreature Polymorph enablers or planeswalkers.
2. **Untouched mana rocks / noncreature boards:** `T6 Mana (Ctrl / Wipe)` is identical (`5.41 / 5.41` for `precon_simic_base` and `5.64 / 5.64` for `cedh_blue_farm_base`), confirming `Stress(wipes=(5,))` never touches mana rocks or noncreature permanents (so `nonland_wipe` and artifact/enchantment sweep vulnerability cannot be measured yet).
3. **Commander-recast distortion:** `cedh_blue_farm_base` shows `77.8%` `W+1` recovery under the creature proxy solely because cheap partners (*Tymna*/*Kraum*) recast immediately, even though noncreature value engines (*Rhystic Study*, *Mystic Remora*, rocks) remain unmodeled.


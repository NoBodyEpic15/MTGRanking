# PR #32 Blind Draw Evaluation v1 — Joint Adjudication & Scoring Results

- **Benchmark Branch & Commit:** `feat/card-understanding-benchmark` @ `ecb1ec620ddad2a3aa62393d8f1cdefa181be1c9` (PR #32)
- **Current `main` Audit Commit:** `0739ffba907f0cf8b984242fdd2de5c814100234`
- **Sample Size:** `N = 100` blind front-face texts (`engine/benchmarks/draw_review.csv`), disjoint from the `76`-card development set (`draw_development.json`)
- **Rubric Protocol:** [`ANTIGRAVITY_DRAW.md`](ANTIGRAVITY_DRAW.md) & [`BLIND_DRAW_REVIEW_STATUS.md`](BLIND_DRAW_REVIEW_STATUS.md)

---

## 1. Blinding, Cryptographic Provenance & Exact Reproduction

1. **Zero Tuning / Prediction Leakage:**
   - **Reviewer 1 (Antigravity)** froze `draw_review_reviewer1_ecb1ec62.csv` (`SHA-256: 844af6616ad38c2899a97ad5935e785dca77cca721e80da01408bd6fa04bc62b`) before reading any PR #32 predictions.
   - **Reviewer 2 (Human)** completed independent labeling blindly outside Git (`SHA-256: be01aa5fe10fdb93b29b1e029b43cfeddb2572fb97866fa6234eb6faf690df08`; `7` Excel whole-row quoted comma-name lines unpacked cleanly without altering IDs or hashes).
   - **Joint Adjudication Freeze:** All disagreements and boundary blanks were resolved jointly with the project owner and frozen read-only outside Git (`draw_review_adjudicated_ecb1ec62.csv`, **`SHA-256: 77c377c86d24ef5704d8962b36869d33c98b3988244648459afe2676041634e9`**) **strictly before** opening `draw_study.py`, `draw_methods.py`, `draw_results.json`, or `DRAW_STUDY.md`.
2. **Data & Scorer Fidelity:**
   - `id` + `front_sha256` match across `draw_review.csv`, R1, R2, adjudicated `answers.csv`, and Scryfall Oracle records: **`100 / 100`** (`0` mismatches).
   - Development-set check (`benchmarks.draw_study.compare` across all `76` cards of `draw_development.json` against frozen `ecb1ec62` code) reproduced [`draw_results.json`](../../engine/benchmarks/draw_results.json) **`100%` bit-for-bit (`76 / 76`)**.

---

## 2. Pre-Adjudication Inter-Rater Agreement (`R1` vs. `R2`)

| Comparison Slice | Count | Result |
| --- | ---: | --- |
| Exact `true`–`true` agreement | 74 | Agreed positive |
| Exact `false`–`false` agreement | 10 | Agreed negative |
| Direct contradictions (`true` vs. `false` or `false` vs. `true`) | **0** | Zero conflict |
| Unresolved by R2 only (`R1 = true`, `R2 = ""`) | 13 | 1× Oracle wording check (*Bazaar of Baghdad*) + 12× conditional/keyword draws |
| Unresolved by R1 only (`R1 = ""`, `R2 = true`) | 3 | *Soul Ransom* (`opponent-only`), *Vibranium Strike Gauntlets*, *Epiphany Storm* |
| **Doubly-Labeled Binary Agreement (`N = 84`)** | **84** | **100.0% raw agreement (`Cohen's κ = 1.0000`)** |
| **3-Way Exact Match Incl. Blanks (`N = 100`)** | **84** | **84.0%** |

### Joint Adjudication Resolutions (Locked Prior to Scoring)
- **#034 *Bazaar of Baghdad* → `true`:** Official Scryfall Oracle text states `{T}: Draw two cards, then discard three cards.` (older printings wrote "take", but normalized Oracle rules text is an explicit controller draw).
- **12 Conditional / Intrinsic-Keyword Draws → `true`:** Per [`ANTIGRAVITY_DRAW.md`](ANTIGRAVITY_DRAW.md) (*"Can a front-face spell or ability directly cause its controller to draw at least one card **in any legal situation**? Count ... intrinsic keywords and conditional draws"*), all 12 were confirmed `true`: *Workshop Warchief* (*Blitz*), *Goblin Surveyor* (*Max speed*), *Nimble Trapfinder*, *Coercive Portal*, *Canyon Crab*, *Smuggler's Share*, *Izzet Generatorium*, *Culmination of Studies*, *The First Iroan Games*, *Blessing of Frost*, *Nissa's Defeat*, and *Owlbear Shepherd*.
- **#014 *Soul Ransom* → `true`:** Under the strict *"any legal situation"* rule, an opponent legally activating the ability instructs the Aura's controller to draw two cards (matching R2).
- **#017 *Vibranium Strike Gauntlets* & #052 *Epiphany Storm* → `true`:** Both grant a draw ability to an existing equipped/enchanted creature you control rather than generating a separate object like a Clue token (matching R2).
- **Final Frozen Ground Truth (`77c377c8...`):** **`90 true` (`90.0%`)**, **`10 false` (`10.0%`)**, **`0` unresolved**.

---

## 3. Official Blind Scoring Results (`N = 100`, `90 true / 10 false`)

### 3.1 Frozen PR #32 Baseline (`ecb1ec62`) vs. Current `main` (`0739ffb`)

| Method | Code Revision | Correct / 100 | Overall Acc. | Attempted | Attempted Acc. | TP | FP | TN | FN | Abstain (+ / -) | Precision | Recall |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **`baseline`** (`signals.extract_profile`) | `ecb1ec62` (PR #32) | **86** | **86.0%** | 100 | 86.0% | **76** | **0** | **10** | 14 | 0 | **100.0%** | **84.4%** |
| **`baseline`** (`signals.extract_profile`) | `0739ffb` (`main`) | 81 | 81.0% | 100 | 81.0% | 71 | **0** | **10** | 19 | 0 | **100.0%** | 78.9% |
| **`grammar`** (`draw_methods.grammar`) | `ecb1ec62` (= `0739ffb`) | 77 | 77.0% | 81 | **95.1%** | 70 | **0** | 7 | **4** | 19 (+16 / -3) | **100.0%** | 77.8% |
| **`ml`** (`DrawNB` on 76 dev cards) | `ecb1ec62` (= `0739ffb`) | 59 | 59.0% | 100 | 59.0% | 51 | 2 | 8 | 39 | 0 | 96.2% | 56.7% |
| **`hybrid`** (`grammar` + `ml` fallback) | `ecb1ec62` (= `0739ffb`) | 80 | 80.0% | 100 | 80.0% | 72 | 2 | 8 | 18 | 0 | 97.3% | 80.0% |

### 3.2 Three-Card Boundary Sensitivity Check (`87 true / 13 false`)

To confirm conclusions do not hinge on the 3 R1-flagged rubric boundary cases (*Soul Ransom*, *Vibranium Strike Gauntlets*, *Epiphany Storm*), we re-scored the identical frozen predictions treating all 3 as `false` (`87 / 13`):

| Method (`ecb1ec62` / `main`) | Overall Acc. | Attempted Acc. | TP | FP | TN | FN | Abstain (+ / -) | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **`baseline` (`ecb1ec62`)** | **89.0%** | 89.0% | 76 | **0** | 13 | 11 | 0 | **100.0%** | **87.4%** |
| **`baseline` (`0739ffb`)** | 84.0% | 84.0% | 71 | **0** | 13 | 16 | 0 | **100.0%** | 81.6% |
| **`grammar`** | 79.0% | **97.5%** | 70 | **0** | 9 | **2** | 19 (+15 / -4) | **100.0%** | 80.5% |
| **`hybrid`** | 81.0% | 81.0% | 71 | 3 | 10 | 16 | 0 | 95.9% | 81.6% |
| **`ml`** | 58.0% | 58.0% | 49 | 4 | 9 | 38 | 0 | 92.5% | 56.3% |

**Result:** The architectural ranking is unchanged under either boundary convention.

---

## 4. Error, Abstention & Regression Analysis

### A. Why `grammar` Excels on Precision (`100.0%`) but Loses Coverage (`81.0%`)
`grammar` achieved **`0` false positives** across all `100` blind cards and **`95.1%` attempted accuracy** (`97.5%` under the `87/13` check), missing only `4` attempted positives and abstaining cleanly on `19` cases:
- **Abstentions (`19` = `16` pos + `3` neg):**
  - `9` **Cycling** cards & `1` **Connive** card (*Revel Ruiner*): explicitly forced to `None` in `draw_methods.grammar` (even though `baseline` catches all `9` Cycling cards cleanly at `100%` precision via Scryfall `keywords`).
  - `2` **Saga draw chapters** (*The City on the Edge of Forever*, *Old Fat Spider Can't See Me*): Roman-numeral em-dash prefixes (`II — You draw...`, `III, IV — Draw...`) fall outside `^|[:,•] |then`.
  - `2` **Compound clause-chained draws** (*Dimir Cutpurse* `"...discards a card and you draw a card"`, *Gix, Yawgmoth Praetor* `"If they do, they draw a card."`).
  - `1` **Optional shared draw** (*Truce* `"Each player may draw..."`) + `1` **opponent-activated Aura** (*Soul Ransom*).
  - `3` **Draw-trigger punishers/millers** (`label = false`: *Wolfbat*, *Phyrexian Tyranny*, *Psychic Corrosion*) where abstaining prevented false positives.
- **False Negatives (`4`):** *Workshop Warchief* (*Blitz* reminder text stripped by `clean()`), *Nimble Trapfinder* (party-granted combat trigger inside quotes), *Vibranium Strike Gauntlets*, and *Epiphany Storm* (quoted abilities granted to attached permanent).

### B. Why `DrawNB` (`ml`) Failed Generalization (`59.0%`) and Hurt `hybrid` (`80.0%`)
- Trained on only `76` selected cards (`draw_development.json`), `DrawNB` achieved `82.9%` on dev LOO but dropped **23.9 percentage points to `59.0%` (`39` FNs)** on unbiased blind cards — missing all `9` Cycling cards, Sagas, *Landfall* triggers (*Seer's Sundial*), *Shorikai, Genesis Engine*, *Abundant Growth*, etc.
- Worse, falling back to `DrawNB` whenever `grammar` abstained turned `grammar`'s clean abstentions into **every single False Positive (`2/2`: *Phyrexian Tyranny*, *Psychic Corrosion*)** while still missing `18` true positives (`14` more FNs than `grammar` alone, and `4` more than `baseline` at `ecb1ec62`)!

### C. Blind Regression Detected in Production `signals.py` (`ecb1ec62` → `0739ffb`: `86% → 81%`)
Comparing `signals.extract_profile` at `ecb1ec62` vs. current `main` (`0739ffb`) on the identical blind set surfaced **11 individual card flips**:
- **Fixed (`3` FNs → TP):** *Dimir Cutpurse*, *Tower of Fortunes*, *Clockwork Fox*.
- **Regressed (`8` TPs → FN):** *Esper Charm*, *Tinybones, Trinket Thief*, *The City on the Edge of Forever*, *Hired Hexblade*, *Canyon Crab*, *Old Fat Spider Can't See Me*, *Culmination of Studies*, *Owlbear Shepherd*.
- **Root Cause in [`signals.py`](../../engine/app/card_intel/signals.py#L214-L227):** PR #45 tightened `RESOURCE_RULES["draw"]` to require `^ | then | and` and kept `EFFECT_PREFIX` stripping only up to the **first** comma:
  1. Modal bullets (`• Draw two cards.` in *Esper Charm*) aren't split on bullets/newlines and start with `• `.
  2. Two-clause trigger+if preambles (*Tinybones*, *Hired Hexblade*, *Canyon Crab*, *Owlbear Shepherd* — `At end step, if <condition>, draw a card`) strip only the timing clause up to the first comma, leaving `, if <condition>,` in front of `you draw`/`draw`.
  3. Saga chapter headers (`II — `, `III, IV — `) lack a `when`/`whenever`/`if`/`at the beginning` keyword in `EFFECT_PREFIX`.
  4. Loop preambles (`For each blue card exiled this way, draw a card.` in *Culmination of Studies*) precede the draw instruction with `for each ...,`.

---

## 5. Architecture Verdict & Next Recommendations

1. **Reject naive `Grammar + Small-Data NB Fallback`:** `hybrid` (`80.0%`, `2` FPs) performed **worse than deterministic `baseline`** (`86.0%` @ `ecb1ec62`, `0` FPs) and sacrificed `grammar`'s `100.0%` precision by trusting `DrawNB` on unresolved trigger-condition clauses (`Phyrexian Tyranny`, `Psychic Corrosion`).
2. **Primary Recommendation — Deterministic Structured Clause Parser + Explicit Abstention Boundary:**
   - Unifying `grammar`'s subject/replacement/conditional clause handling with explicit keyword handlers (`Cycling`, `Connive`, `Blitz`), Saga chapter prefixes (`[IVX,\s]+ — `), modal bullets (`• `), loop/if multi-comma stripping, and structured `"draws"` attribution fixes virtually all `14–19` deterministic misses **with zero loss of `100%` precision** (`grammar` attempted accuracy already sits at `95.1%–97.5%`).
   - Reserve offline ML strictly for **low-confidence candidate suggestion / human review queues** — never silently promoting an abstained rule into production graph edges (`never auto-emit positive signal from NB fallback`).
3. **Rule: Do NOT Tune on This 100-Card v1 Sample:** Per [`ANTIGRAVITY_DRAW.md`](ANTIGRAVITY_DRAW.md), keep v1 frozen permanently. Any regression fix in `signals.py` should target general syntactic structures (*modal bullets*, *multi-comma trigger conditionals*, *Saga chapters*, *for-each clauses*) verified against a new evaluation corpus.
4. **Build a Stratified v2 Draw Evaluation Set (`N ≈ 100`, ~50/50 Balanced):**
   - Because Scryfall's `\bdraws?\b` text filter yielded a **`90:10` class skew**, v1 cannot stress-test false positives hard enough (`10` negatives total).
   - Construct v2 with explicit balanced negative strata (~`50` true / `50` false): opponent-only draws, draw restrictions/locks (*Narset*, *Spirit of the Labyrinth*, *Notion Thief*), pure replacement doublers (*Alhammarret's Archive*, *Teferi's Ageless Insight*), draw-event punishers (*Sheoldred*, *Psychic Corrosion*, *Smothering Tithe*), Clue/Blood/Map token generators (*Investigate*), and impulse/exile-play lookalikes.

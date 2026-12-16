# Blind Draw Evaluation Status (`feat/card-understanding-benchmark` · v1)

- **Reviewed Benchmark Branch & Frozen Commit:** `feat/card-understanding-benchmark` @ `ecb1ec620ddad2a3aa62393d8f1cdefa181be1c9` (PR #32, Draft)
- **Baseline Code Commit:** `main` @ `ca2e2b6900a62cfdbcf6588e6ffcfcb4fd2dac80` (also audited against `main` @ `0739ffb`)
- **Pinned Oracle Snapshot Reference:** `mechanics_audit.json` SHA-256 `181fcaf0969f9d4c8035e4c0b02a5715e567b0f37484d0d9d587c76833a1420f`
- **Sample Size:** `N = 100` cards (`engine/benchmarks/draw_review.csv`)
- **Validation Status:** **Complete · Jointly Adjudicated & Scored** — see [`BLIND_DRAW_V1_RESULTS.md`](BLIND_DRAW_V1_RESULTS.md)

---

## 1. Blinding & Integrity Attestation

In accordance with [`ANTIGRAVITY_DRAW.md`](https://github.com/NoBodyEpic15/MTGRanking/blob/ecb1ec620ddad2a3aa62393d8f1cdefa181be1c9/docs/validation/ANTIGRAVITY_DRAW.md):

1. **Zero Prediction / Model Inspection:** Both reviewers completed blind passes **before** opening, executing, or inspecting any benchmark prediction, method, development set, or result files (`draw_results.json`, `draw_methods.py`, `draw_study.py`, `DRAW_STUDY.md`, `draw_development.json`, `test_draw_study.py`).
2. **Independent Scryfall Verification (`100 / 100` Exact Match):** All `100` manifest entries in `draw_review.csv` (`ecb1ec62`) resolved via Scryfall `oracle_id`, normalized to front-face text (`split("//")[0].strip()`), matched `front_sha256` **100 / 100** (`0` mismatches), and the `76` `draw_development.json` records reproduced [`draw_results.json`](../../engine/benchmarks/draw_results.json) **100% bit-for-bit (`76 / 76`)**.
3. **Zero Individual Label Leakage in Git:** Individual answers and raw Oracle text remain strictly outside Git (`scratch/`).
4. **Cryptographic Pre-Registration & Freeze Digests:**
   - **Reviewer 1 CSV (`draw_review_reviewer1_ecb1ec62.csv`):** `844af6616ad38c2899a97ad5935e785dca77cca721e80da01408bd6fa04bc62b`
   - **Reviewer 2 CSV (`draw_review_reviewer2.csv.csv`):** `be01aa5fe10fdb93b29b1e029b43cfeddb2572fb97866fa6234eb6faf690df08`
   - **Frozen Adjudicated Answers (`draw_review_adjudicated_ecb1ec62.csv`, read-only prior to scoring):** `77c377c86d24ef5704d8962b36869d33c98b3988244648459afe2676041634e9`

---

## 2. Pre-Adjudication Agreement & Final Ground Truth (`N = 100`)

| Stage / Slice | `true` | `false` | Blank / Ambiguous | Notes |
| --- | ---: | ---: | ---: | --- |
| **Reviewer 1 (Blind)** | 87 | 10 | 3 | Left *Soul Ransom*, *Vibranium Strike Gauntlets*, *Epiphany Storm* open |
| **Reviewer 2 (Blind)** | 77 | 10 | 13 | Left *Bazaar of Baghdad* + 12 conditional/keyword draws blank with notes |
| **Pre-Adjudication Agreement** | 74 TT | 10 FF | 0 contradictions | **`100.0%` binary agreement (`N = 84`, `Cohen's κ = 1.0000`)**; `84%` 3-way match |
| **Final Frozen Adjudicated (`77c377c8...`)** | **90** | **10** | **0** | All 16 boundary/conditional cases resolved jointly before scoring |

---

## 3. Scored Headline Summary (`N = 100`, Full Analysis in `BLIND_DRAW_V1_RESULTS.md`)

- **`baseline` (`signals.extract_profile` @ `ecb1ec62`):** **`86.0%`** overall (`TP=76, FP=0, TN=10, FN=14`, `0` abstentions, **`100.0%` Precision**). On `main` @ `0739ffb`, `baseline` scored **`81.0%`** (`TP=71, FN=19`, `0` FPs — 3 FNs fixed vs. **8 newly introduced FNs** from stricter comma/bullet/Saga/for-each stripping).
- **`grammar` (`draw_methods.grammar`):** **`77.0%`** overall / **`95.1%` attempted accuracy** (`TP=70, FP=0, TN=7, FN=4`, **`19` abstentions** `+16/-3`, **`100.0%` Precision**).
- **`ml` (`DrawNB` on 76 dev cards):** **`59.0%`** overall (`TP=51, FP=2, TN=8, FN=39`, `96.2%` Precision, `56.7%` Recall).
- **`hybrid` (`grammar` + `ml` fallback):** **`80.0%`** overall (`TP=72, FP=2, TN=8, FN=18`, `97.3%` Precision, `80.0%` Recall — hurt by `DrawNB` fallback FPs/FNs).

---

## 4. Next Steps (Do Not Tune on v1)

1. **[x] Completed:** Independent R1 & R2 blind reviews, pre-adjudication agreement (`κ = 1.0000`), joint adjudication freeze (`77c377c8...`), and one-shot scoring reported in [`BLIND_DRAW_V1_RESULTS.md`](BLIND_DRAW_V1_RESULTS.md).
2. **[ ] Never tune on this 100-card v1 sample:** Keep `90:10` v1 sealed as a historical checkpoint only.
3. **[ ] Build stratified v2 draw evaluation corpus (~`50/50` positive/negative):** Expand adversarial negative coverage (opponent-only draws, restrictions, replacement doublers, draw-event punishers, Clues, and impulse-draw lookalikes), then fix the syntactic draw gaps identified in `BLIND_DRAW_V1_RESULTS.md` deterministically (never via naive NB fallback).


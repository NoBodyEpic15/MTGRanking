# MTGRanking — Project Plan & Live Progress

## 2026-12-22 — Stratified `50/50` Draw Evaluation Benchmark v2 (`feat/draw-v2-stratified-benchmark`)

- Built the balanced `50/50` **Stratified Draw Evaluation Benchmark v2** (`12` strata × `10` unique Commander-legal cards = `120` manually audited cards, `0` internal overlaps, `0` overlaps with PR #32 v1 dev/blind, `mechanics_audit.json`, or the private `N = 45` mechanics holdout), deterministically split `5` dev + `5` blind per stratum without touching frozen PR #32 v1 (`77c377c8...`) or production parser code:
  - Public dev corpus [`draw_v2_dev.json`](engine/benchmarks/validation/draw_v2_dev.json) (`N = 60`, `30 true / 30 false`, SHA-256 `497a462bfa1d813b08afed689d10a27682654beb4d5fee86f3796aa2abf81a8b`).
  - Sealed blank blind manifest [`draw_v2_blind_manifest.csv`](engine/benchmarks/validation/draw_v2_blind_manifest.csv) (`N = 60`, empty `label`/`notes`, SHA-256 `0bcbd862d2a08647eb2bffca2ca34c80113d20edbf7c5a96d333ca0148202678`); private Reviewer 1 labels saved outside Git (`chmod 444`, SHA-256 `8e1eb36cf0213e44267e84d65c45921eafdd454bb7d051ba4988d25cd3afa238`) and **uninspected** by any classifier.
- Implemented offline evaluator [`draw_v2_eval.py`](engine/benchmarks/validation/draw_v2_eval.py) (`--summary`, `--json`, `--check-disjoint`, optional `--dev-cache`) and integrity/metric tests [`test_draw_v2_validation.py`](engine/tests/test_draw_v2_validation.py) (`6/6` passed).
- Recorded `main` (`3a715eb`) diagnostic baseline on `draw_v2_dev.json` in [`DRAW_V2_BENCHMARK.md`](docs/validation/DRAW_V2_BENCHMARK.md) (`DrawNB` trained only on frozen PR #32 `draw_development.json`):
  - `baseline`: **`78.3%` Acc** (`TP=17, FP=0, TN=30, FN=13`, **`Prec=100.0%`**, `Rec=56.7%`, `Spec=100.0%`, `0/5` on modal/Saga, `1/5` on symmetric/draw-step, `2/5` on keyword draws).
  - `grammar`: **`61.7%` Acc / `97.4%` Attempted Acc** (`TP=20, FP=0, TN=17, FN=1, Abst=22 (+9/-13)`, **`Prec=100.0%`**, `Cov=63.3%`).
  - `ml` (`DrawNB`): `61.7%` Acc (`TP=20, FP=13, TN=17, FN=10`, `0/5` on opponent-only draw); `hybrid` (`grammar` + `DrawNB`): `80.0%` Acc (`TP=25, FP=7, TN=23, FN=5`, **`Prec=78.1%`**) — confirming under `50/50` balance that naive NB fallback introduces `7` FPs whereas the deterministic `baseline ∪ grammar` union reaches `24/30` (`80.0%` recall) with `0` FPs.
- Updated [`engine/benchmarks/validation/README.md`](engine/benchmarks/validation/README.md) and [`CODEX_NEXT_ACTIONS.md`](docs/validation/CODEX_NEXT_ACTIONS.md); blind v2 awaits independent Reviewer 2 labeling and Codex's next frozen parser release.

## 2026-12-16 — PR #32 Blind Draw Evaluation v1 Complete (`docs/blind-draw-v1-results`)

- Completed joint blind review & frozen adjudication (`90 true / 10 false`, `0` contradictions, `100.0%` binary agreement / `Cohen's κ = 1.0000` across `84` doubly-labeled cards; `R1=844af661...`, `R2=be01aa5f...`, frozen `answers.csv=77c377c8...` strictly outside Git) prior to reading any PR #32 outputs, reproducing `draw_results.json` `76/76` bit-for-bit on the development set.
- Executed one-shot blind scoring (`N = 100`) on frozen PR #32 (`ecb1ec62`) and audited current `main` (`0739ffb`), documented in [`BLIND_DRAW_V1_RESULTS.md`](docs/validation/BLIND_DRAW_V1_RESULTS.md) and [`BLIND_DRAW_REVIEW_STATUS.md`](docs/validation/BLIND_DRAW_REVIEW_STATUS.md):
  - `baseline` (`signals.extract_profile`): **`86.0%`** (`TP=76, FP=0, TN=10, FN=14`, **Precision `100.0%`**) at `ecb1ec62`, regressing to **`81.0%`** (`TP=71, FN=19`, `0` FPs) on `0739ffb` (`3` fixed vs. `8` new misses from modal bullets, two-comma conditionals, Saga headers, and `For each` preambles).
  - `grammar` (`draw_methods.grammar`): **`77.0%`** overall / **`95.1%` attempted accuracy** (`TP=70, FP=0, TN=7, FN=4`, `19` abstentions `+16/-3`, **Precision `100.0%`**).
  - `ml` (`DrawNB`): **`59.0%`** (`TP=51, FP=2, TN=8, FN=39`); `hybrid` (`grammar` + `DrawNB` fallback): **`80.0%`** (`TP=72, FP=2, TN=8, FN=18`, introducing the only 2 FPs on *Phyrexian Tyranny* and *Psychic Corrosion*).
- Sensitivity check flipping the 3 boundary cards (*Soul Ransom*, *Vibranium Strike Gauntlets*, *Epiphany Storm*) to `87/13` kept the identical architecture order (`baseline` `89%`/`84%` > `hybrid` `81%` > `grammar` `79%` overall / `97.5%` attempted > `ml` `58%`). Recommended rejecting naive NB fallback, unifying deterministic grammar + keyword extraction cleanly, keeping v1 sealed against tuning, and building a balanced ~`50/50` stratified v2 corpus ([`CODEX_NEXT_ACTIONS.md`](docs/validation/CODEX_NEXT_ACTIONS.md)).

## 2026-12-16 — Cloud Deployment Readiness, Cold-Start UX & Boardwipe Game Logger (`feat/deploy-readiness-and-wipe-logger`)

- Verified [`engine/Dockerfile`](engine/Dockerfile) builds cleanly on `main` (`df6552e`) and starts `uvicorn app.main:app` with passing `/health`, `/api/v1/samples`, `POST /api/v1/analyze` (`precon_simic`), and CORS preflight (`OPTIONS`) responses.
- Updated [`render.yaml`](render.yaml) (`plan: free`) and added a 10–15 minute live deployment checklist in [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) covering Supabase Direct (`:5432`) vs. Pooler (`:6543`), GitHub Actions Weekly Scryfall Sync, Render Free Blueprint, and Vercel (`VITE_API_BASE_URL`).
- Added [`backendHealth.ts`](frontend/src/lib/backendHealth.ts) cold-start retry logic, updated [`api.ts`](frontend/src/lib/api.ts) with `AbortSignal` probes + single cold-start analyze retry, and added `Waking server...`, `sample-only` mode notice, and inline `Retry` controls in [`App.tsx`](frontend/src/App.tsx).
- Built interactive Boardwipe Game Logger [`wipeLogger.ts`](frontend/src/lib/wipeLogger.ts) + [`BoardwipeLoggerView.tsx`](frontend/src/components/BoardwipeLoggerView.tsx) + [`wipeLogger.test.ts`](frontend/tests/wipeLogger.test.ts): enforces byte-for-byte parity with the 25-column [`boardwipe_recovery_log_template.csv`](docs/validation/boardwipe_recovery_log_template.csv) schema, session-level `dev`/`holdout` split locks, active-deck pre-fill (`creature_gowide` `REC-CREATURE`, etc.), cascade-wipe workflow, and split-filtered CSV import/export.
- Verified with Docker container smoke checks, `npm run test` (`16/16`), `npm run typecheck`, `npm run build`, `ruff check engine database`, backend `pytest` (`382 passed, 3 skipped`), and desktop (`1440×900`) + mobile (`375×812`) live browser QA (`0` console/page errors, `0` horizontal overflow). PR #32 blind draw labels remain sealed (`844af661...`) pending Reviewer 2.

## 2026-12-16 — Boardwipe Evaluation Harness & Discard/Wipe Validation (`feat/boardwipe-eval-harness-and-discard-suite`)

- Built offline evaluation and verification harness [`boardwipe_eval.py`](engine/benchmarks/validation/boardwipe_eval.py) + unit tests [`test_boardwipe_validation.py`](engine/tests/test_boardwipe_validation.py) (`8` tests): validates [`boardwipe_recovery_log_template.csv`](docs/validation/boardwipe_recovery_log_template.csv) headers/invariants and `session_id`/`game_id` `dev`/`holdout` split isolation, computes Kaplan–Meier recovery curves with 95% Wilson CIs conditioned on `pre_wipe_established`, evaluates paired no-wipe control gaps (`compute_paired_control_gap`, `score_predictions`), and blocks `--split holdout`/`all` unless `--allow-holdout` is explicitly passed.
- Executed reproducible read-only `SequencedSimulator` baseline on `cb685dd` (`iterations=400`, `seed=61703`, `W=5`, `T_max=11`, marked `unmeasured_in_current_sim=true` in [`BOARDWIPE_RECOVERY_EXPERIMENT.md`](docs/validation/BOARDWIPE_RECOVERY_EXPERIMENT.md)): `precon_simic_base` (`380/400` est. @ T5, `5.41/5.41` T6 mana, `91.6%` proxy KM W+2, `+8.4pp` gap), `jace_polymorph_base` (`6/400` est. / `98.5%` unest., `16.7%` proxy KM W+2, `+83.3pp` gap), `cedh_blue_farm_base` (`370/400` est., `5.64/5.64` T6 mana, `87.0%` proxy KM W+2, `+13.0pp` gap) — empirically exposing noncreature-engine invisibility and untouched mana rocks under current `Stress(wipes=...)`.
- Independently validated PR #52 (`183233a`) and expanded the public validation suite (`N = 258 → 274`) with `16` real-Oracle discard-in-context and boardwipe-staple cases (`LA-066..074`, `LE-057..063`), promoted [`baseline.json`](engine/benchmarks/validation/baseline.json) to `cb685dd` (`TP=99, FP=4, TN=102, FN=33, ABSTAIN=16, UNSUPPORTED=20`, **Precision `96.1%`**, `0` regressions): confirmed *Necropotence* suppression, *Ward—Discard*, and linked 2026 `"this artifact"` discard payoffs (*Bag of Holding*, *Containment Construct*, *Currency Converter*), while logging typed discard triggers (*Bone Miser*), pre-errata card-name self-references, *Midnight Reaper*, and *Meren* as `known_limitation` (`CODEX_NEXT_ACTIONS.md`).
- Updated [`engine/benchmarks/validation/README.md`](engine/benchmarks/validation/README.md), [`BOARDWIPE_RECOVERY_EXPERIMENT.md`](docs/validation/BOARDWIPE_RECOVERY_EXPERIMENT.md), [`BOARDWIPE_GAME_LOG_PROTOCOL.md`](docs/validation/BOARDWIPE_GAME_LOG_PROTOCOL.md), and [`CODEX_NEXT_ACTIONS.md`](docs/validation/CODEX_NEXT_ACTIONS.md). PR #32 blind draw labels remain sealed (`844af661...`) while Reviewer 2 finishes blind labeling.

## 2026-12-16 — Discard costs and linked payoffs

- Restore controller discard from supported activation, cast and equip costs. Ward and the tested opponent-only or shared instructions stay out of automatic controller supply.
- Only use the supported discard-exile triggers as positive graph evidence when their own text or a linked ability on the same face provides a payoff. Bag of Holding, Containment Construct and Toluz retain their links. Necropotence's exile trigger no longer projects as a positive discard link.
- The December 14 Oracle snapshot shows 1,274 legal card names with front discard supply versus 1,010 at `8c667a0` (278 added, 14 removed). These are extraction counts. Regression tests require Lion's Eye Diamond to supply discard while linking to Rielle and Bag but not Necropotence. Payoff evidence retains the linked Oracle line.
- The public 244-case gate passes with no changed outcome and no regression. Offline pytest passed with 374 tests and three skips. Ruff, calibration, frontend verification and the Oracle mechanics audit passed.
- Next add typed discard predicates for card type, random discard and the relation between reflexive triggers and their originating effect. Preserve unknown or ambiguous exile links for later modeling.

## 2026-12-16 — UI/UX Overhaul & Plain-English Magic Copy (`feat/ui-ux-overhaul-and-clear-copy`)

- Reorganized [`App.tsx`](frontend/src/App.tsx) into a 5-tab workspace (**Summary**, **Decklist**, **Mana & Goldfish**, **Combos & Synergy**, **Compare & History**) with collapsible [`ImportPanel`](frontend/src/components/ImportPanel.tsx) (auto-collapses after analysis into a compact Active Deck bar), collapsible `AnalysisCoverageAccordion` in [`AnalysisExplainabilityPanel.tsx`](frontend/src/components/AnalysisExplainabilityPanel.tsx) (auto-expands on degraded coverage), and collapsible Goldfish assumptions/scenarios in [`SimulationExplorer.tsx`](frontend/src/components/SimulationExplorer.tsx).
- Split [`ChartsSection.tsx`](frontend/src/components/ChartsSection.tsx) into `DeckBreakdownRadarCard` (Summary tab) and `ManaCurveAndFixingSection` (Mana & Goldfish tab, removing the duplicate Goldfish quartile preview), capped [`ScoreHeroBanner.tsx`](frontend/src/components/ScoreHeroBanner.tsx) Game Changers at 8 chips with `+N more` and a `Filter in Decklist` jump (via `initialFilterOverride` in [`DecklistExplorer.tsx`](frontend/src/components/DecklistExplorer.tsx)), grouped header actions into an `Export` dropdown, and wired Commander themes + synergy shortcuts into [`CommanderLensCard.tsx`](frontend/src/components/CommanderLensCard.tsx).
- Simplified UI headings and labels across [`App.tsx`](frontend/src/App.tsx), [`ScoreHeroBanner.tsx`](frontend/src/components/ScoreHeroBanner.tsx), [`InspectorTabs.tsx`](frontend/src/components/InspectorTabs.tsx), [`StrategyIntelligenceCard.tsx`](frontend/src/components/StrategyIntelligenceCard.tsx), [`TransparentMathDrawer.tsx`](frontend/src/components/TransparentMathDrawer.tsx), [`DeckComparisonView.tsx`](frontend/src/components/DeckComparisonView.tsx), [`MetricExplainer.tsx`](frontend/src/components/MetricExplainer.tsx), [`simulation.ts`](frontend/src/lib/simulation.ts), and [`deckCompare.ts`](frontend/src/lib/deckCompare.ts) into plain-English Magic terms while keeping `Card Intelligence V3+ Attributes`, `Effective eCMC`, `reportExport.ts` test-locked strings, and honest Goldfish-never-win-rate phrasing intact.
- Verified with `ruff check engine database`, backend `pytest`, `benchmarks.calibrate --check`, `benchmarks.validation.runner --summary --check-baseline`, frontend `npm run test` (11/11), `npm run typecheck`, `npm run build`, and live desktop (`1440x900`) & mobile (`375x812`) Playwright browser QA.

## 2026-12-16 — Independent Validation of PR #39/#40 & Suite Expansion (`feat/validate-pr39-pr40-and-targeting-suite`)

- Measured PR #40 (`a96eda8`) against the frozen `38caacd` `N = 204` baseline: all `6/6` tracked sacrifice-attribution false positives (`LA-028`, `LA-029`, `LA-030`, `LA-031`, `LB-026`, `LE-025`) flipped directly `FP → TN` (`Precision: 70.4% → 76.0%`, `Attempted Accuracy: 65.2% → 68.9%`), with zero regressions.
- Extended [`engine/benchmarks/validation/`](engine/benchmarks/validation/) (`evaluator.py`, `cases/level_*.json`, `baseline.json`, `README.md`) from `204` → `244` non-holdout real-Oracle cases covering PR #39 targeting compilation/recheck/cleanup and PR #40 actor attribution (`TP=71`, `FP=21`, `TN=72`, `FN=36`, `ABSTAIN=23`, `UNSUPPORTED=21`, `Precision=77.2%`, `Attempted Accuracy=71.5%`).
- Published [`PR39_PR40_REVIEW.md`](docs/validation/PR39_PR40_REVIEW.md) and updated [`CODEX_NEXT_ACTIONS.md`](docs/validation/CODEX_NEXT_ACTIONS.md) (`a075093`): flagged `"Any opponent may activate this ability"` + asymmetric `"another"` in `sacrifice.py`, `mechanics_lab.enter()` rejecting `Planeswalker` and `Battle` despite `targeting.PERMANENTS`, `_pay()` FIFO mana failure on `Afflict -> Dreadbore` (`BBRCC`), and `use_permanent()` skipping `Draw(2)` stack queuing on *Skullclamp*.

## 2026-12-16 — Independent Review of PR #33/#35/#36 & Next-Action Backlog (`docs/validation-mechanics-engine-review`)

- Executed reproducible real-Oracle probes against `main` (`e3ea727`, covering PRs #33, #35, and #36) across all 15 requested investigation areas and verified prior [`PR30_PR31_REVIEW.md`](docs/validation/PR30_PR31_REVIEW.md) fixes: confirmed PR #35 resolved the greedy sacrifice fallback, `candidates()` casing bug, and *Grave Pact* (`each_other`), while flagging active `P0` bugs (`signals.py:347` projecting `target_player`/`each_player`/`any_player` sacrifices into controller `provides`, *Consecrated Sphinx* dropped by `OTHER`, `instead` replacement doublers like *Alhammarret's Archive* emitting `draw: provides`, `\blifelink\b` keyword-mention false positives, *Shark Typhoon* self-cycling, multi-step greedy mana failures in `_pay()`, lowercase `board.identity`, and `pay_printed_mana` bypassing `unknown` guards) plus sample-deck errors (*Necropotence* downside inverted into `cedh_blue_farm`'s only 3 links).
- Published [`MECHANICS_ENGINE_REVIEW.md`](docs/validation/MECHANICS_ENGINE_REVIEW.md), [`MECHANICS_VALIDATION_PLAN.md`](docs/validation/MECHANICS_VALIDATION_PLAN.md), and the severity/coverage/impact-ranked [`CODEX_NEXT_ACTIONS.md`](docs/validation/CODEX_NEXT_ACTIONS.md). PR #32's blind draw study remains strictly unread and Reviewer 1 labels untouched outside Git.

## 2026-12-16 — Independent Validation of PR #30/#31 & Blind Draw Review Setup (`docs/validation-pr30-pr31-and-blind-draw`)

- Audited PR #30 (`8de3bd06` / merged `0405bac5`) and PR #31 (`43903978` / merged `ca2e2b69`) on [`main` (`ca2e2b69`)](docs/validation/PR30_PR31_REVIEW.md) via live reproducible Python test cases (`parse_sacrifice`, `profile`, `extract_profile`, `observe`, `parse_equipment`): confirmed `Sacrifice.candidates` handles lowercase alternative-type deduplication cleanly, while documenting critical silent regex fallback leaks (`signals.py` undoing `sacrifice.py` safety rejections on `"pay {4} or sacrifice"`, `"artifact and creature"`, and `"with flying"`), 5 opponent-attribution bypasses in `OTHER`, unflagged `"Any player may activate"` costs, discarded `Sacrifice` choice graphs / `enchantment`+`land` drops, `observe()` keyword/first-evidence bugs, `split`-layout second-face drops, and `57:3` label skew + boundary inconsistencies in `mechanics_labels.json`.
- Completed Reviewer 1's 100% blind labeling pass on PR #32's frozen `feat/card-understanding-benchmark` manifest (`ecb1ec62`, `N = 100` cards in `draw_review.csv`), verifying `100/100` Scryfall `oracle_id` + `front_sha256` parity without viewing any predictions or model files ([`BLIND_DRAW_REVIEW_STATUS.md`](docs/validation/BLIND_DRAW_REVIEW_STATUS.md)): `87 true`, `10 false`, `3` ambiguous left blank; raw labels kept private outside Git (`SHA-256: 844af661...`) awaiting Reviewer 2's independent pass and joint adjudication before scoring.

## 2026-12-15 — Codex handoff for Antigravity

Review the [six changes, dependencies and UI checklist](docs/CODEX_HANDOFF_2026-12-15.md).
The [token, counter and defender audit](engine/benchmarks/SPECIFICITY.md) separates
the original 133 decks from the expanded 142. 511 of 695 historical comparisons
favored the original on direct support, 165 tied and 19 favored the substitute.
Scoring stays unchanged. No merges pending joint review have been performed by Codex.

## Goal & Core Philosophy
Build a context-aware Magic: The Gathering Commander (EDH) deck analyzer that evaluates how a deck *actually plays* without using paid LLM/AI calls per deck or simulation.

Every deck evaluation answers 3 distinct questions:
1. **How strong is my deck?** — Absolute Power Rating (`0.0 – 10.0`) + Official WotC Bracket (Dec 2026 ruleset) vs. Effective Play Bracket (`1 – 5`) with Mismatch / Reality Check alerts.
2. **How well is my deck built?** — Deckbuilding Score (`0% – 100%`) measuring how effectively the 99 utilizes the *specific* commander's strategy and potential.
3. **How can my deck improve?** — Concrete structural recommendations (anti-synergy cuts, mana/color bottlenecks, bracket-compliance swaps). Architected cleanly for a future v2 budget/collection-based Deck Optimizer.

## Key Architectural Decisions
- **Stack:** React + TypeScript + Tailwind (`/frontend`, Vercel), Python 3.11+ FastAPI + NumPy (`/engine`), PostgreSQL / Supabase (`/database`).
- **Card Data & Images:** Streamed from Scryfall `oracle_cards` + `oracle_tags` (with `TagHierarchy` parent inheritance) into PostgreSQL via `database/sync_scryfall.py`. Images are rendered directly from Scryfall CDN URLs (never stored locally or in Git).
- **Commander Lens System (`engine/app/lenses/`):** Before scoring the 99, the commander's mechanics activate rule modifiers. Example: *Jace, Multiverse Architect* activates `POLYMORPH_CHEAT_LENS`, which assigns high-CMC cheat targets an Effective CMC (`eCMC`), rewards non-creature token fodder & topdeck manipulation, and penalizes low-impact small creatures as anti-synergy.
- **Pluggable Monte Carlo Simulator (`engine/app/simulator/`):** Built behind a decoupled `BaseSimulator` interface.
  - **v1:** Fast, deterministic NumPy **Goldfish/Role Monte Carlo Simulator** (1,000 runs live; 100,000+ offline via CLI).
  - **Future upgrade path:** Swap in a Rust (PyO3) core or a full MTG rules engine side-project without changing FastAPI or React.
- **Combos:** Fetched via Commander Spellbook API (`find-my-combos`) and cached in PostgreSQL `combo_cache`.

---

## Current Roadmap & Status

### [x] Step 1 — Foundation & Data (`main` — DONE)
- Monorepo scaffolded (`frontend/`, `engine/`, `database/`, `.github/workflows/`).
- PostgreSQL 16 schema + idempotent migration runner (`001_initial_schema.sql`, `database/migrate.py`).
- Streaming `database/sync_scryfall.py` supporting `oracle_cards` + `oracle_tags` (incl. DFC handling and `--local-file`).
- Verified with `ruff`, `pytest` (11 passing), and frontend `typecheck`/`build`.

### [x] Step 2 — Importers & Combos (`feat/step-2-importers-combos` — DONE)
- Plain-text decklist parser (`engine/app/importers/text_parser.py`) supporting Moxfield, Archidekt, and MTGO formats + PostgreSQL/trigram card catalog resolution (`resolver.py`).
- Archidekt URL importer (`archidekt.py`) and Moxfield URL importer (`moxfield.py`, with `MOXFIELD_USER_AGENT` and structured HTTP 502 plain-text fallback on Cloudflare/403).
- Commander legality validator (`validator.py`) covering 100-card total, partner/background/Doctor's Companion pairings, banlist, color identity, and singleton exceptions (*Relentless Rats*, *Seven Dwarves*, *Nazgûl*, Basic Lands).
- Cached Commander Spellbook client (`engine/app/combos/spellbook.py`) backed by PostgreSQL `combo_cache` + FastAPI routes (`POST /api/v1/import`, `POST /api/v1/combos`) and synchronized TypeScript contracts (`frontend/src/types/api.ts`).
- Fixed `.github/workflows/sync-scryfall.yml` to guard empty `DATABASE_URL` in bash instead of job-level `if:`.
- Verified with `ruff check`, `pytest` (25 passing with PostgreSQL 16; 22 passing / 3 DB-skipped offline), and frontend `typecheck`/`build`.

### [~] Step 3 — Commander Lenses, Monte Carlo Simulator & Scoring Engine (Track A and B merged, calibration ongoing)
- **[x] Track A (`feat/step-3-lenses-brackets` — DONE):**
  - Commander Lens system (`engine/app/lenses/`): rule-based DNA detector + `commander_overrides.json` + evaluator covering `POLYMORPH_CHEAT_LENS` (*Jace, Multiverse Architect*, *Kaalia*, *Winota*, *Jalira*), `GRAVEYARD_ENGINE_LENS` (*Muldrotha*, *Meren*, *Teval*), `COST_REDUCTION_LENS` (*Animar*, *Urza*, *Mizzix*), `COMMAND_ZONE_VALUE_LENS` (*Tymna*, *Kraum*, *Korvold*, *Yuriko*, *Kinnan*), and `STAX_CONTROL_LENS` (*Grand Arbiter Augustin IV*).
  - Official Dec 2026 WotC Brackets (`engine/config/wotc_brackets.json`, `engine/app/analyzer/brackets.py`): all 59 categorized Game Changers (`Sol Ring` exempt), 2-card combo / multi-extra-turn / MLD triggers, and downgrade cuts.
  - Static Analyzer & Score Aggregator (`engine/app/analyzer/`): hypergeometric color fixing (`mana_math.py`), 6-pillar scoring (`pillars.py`) with optional `SimulationMetricsInput` hook, Power Rating (`0–10`), Deckbuilding Score (`0–100%`), Official vs. Effective Bracket mismatch alerts, and Improvement Advisor (`scoring.py`).
  - Verified with `ruff check` and `pytest` (35 passing offline; 13 new unit tests across `test_lenses.py`, `test_brackets.py`, `test_analyzer.py`).
- **[x] Track B (PR #4 merged, offline):**
  - Decoupled `BaseSimulator` + NumPy `GoldfishSimulator` (opening hands, free mulligan, effective curve via `eCMC`, mana/turn, commander cast turn, lens payoff turns) wired into `SimulationMetricsInput`.
  - Benchmark calibration suite and golden test decklists in `engine/benchmarks/`.

### [x] Step 4 — Vertical Slice Frontend Dashboard (React + Tailwind) & Goldfish Sidecar
- Unified backend endpoints: `GET /api/v1/samples` (3 complete 100-card decks + offline 248-card Scryfall `InMemoryCardCatalog` fallback with DFC images) and `POST /api/v1/analyze` (text/URL/sample import, Commander legality, Commander Spellbook lookup with graceful fallback, Lens evaluation, and 6-pillar analysis with `FRONTEND_ORIGIN` CORS).
- **Goldfish API & Dashboard Integration (`feat/goldfish-api-dashboard`):**
  - Wired `POST /api/v1/analyze` to `from_resolved`, `GoldfishSimulator`, and `SimulationReport.payload()` (`AnalyzeSimulationPayload`), preserving existing lens evaluations, Spellbook combos, and the untouched static reference score (`simulation_metrics=None`).
  - Updated `ChartsSection` and `ScoreHeroBanner` to render the P25/Mean/P75 quartile mana curve, simulation count & turn window, commander and payoff reach rates, `"Unknown"` for unmeasured fields, and prominent `"Static Analysis Only"` status on incomplete or unresolved imports.
  - Verified with `ruff check`, `pytest`, `python -m benchmarks.calibrate --check`, and `npm run typecheck` / `npm run build` (offline integration and latency tests in `test_analyze_api.py`).

### [x] Step 5 — Cloud Deployment & Frontend Handoff Polish (`feat/step-5-deploy-and-ui-polish` — READY)
- Production container & Blueprint configs: added [`engine/Dockerfile`](engine/Dockerfile), `.dockerignore`, [`render.yaml`](render.yaml), and optional `api` service profile in `docker-compose.yml`, plus [`frontend/vercel.json`](frontend/vercel.json) and [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).
- Supabase PostgreSQL readiness: automatic `sslmode=require`, `postgres://` normalization, and Supavisor Transaction Pooler (`prepare_threshold=None`) handling in `engine/app/db.py`, `database/db_utils.py`, `database/migrate.py`, and `database/sync_scryfall.py`.
- Frontend performance & PR #5 handoff polish: Vite 8 Rolldown chunk splitting + `React.lazy` dashboard loading (0 >500 kB chunks), unopposed-simulation labeling with `Unavailable` vs `0 hits` payoff distinction, Spellbook `Lookup Unavailable` states, and calibration-gated pillar weight display in `TransparentMathDrawer`.

---

## 2026-12-16 — Single-target spell lab

- [Scope and replay](engine/benchmarks/SPELL_LAB.md) extend #37 with
  target checks before payment and on resolution, distinct zone movement,
  temporary stats and cleanup. The 31 previous cases still pass.
- 117 additional development cases across eight type profiles. 316 legal
  pairings and 620 rejections. Fresh-object identity prevents slot reuse
  from redirecting a spell. No live scoring or holdout changes.
- Keep opponent interactions out of this pilot until controller and target
  restrictions have independent coverage. See also the review in #38.

## 2026-12-16 — Spell costs and resolution lab

- [Protocol and Oracle replay](engine/benchmarks/SPELL_LAB.md) on top of
  merged #35 and #36. Matches complete spell text on 31
  distinct cards, with both countered and resolved development cases.
- Tracks actual hand, library, stack, graveyard and exile in isolation.
  The equipment trigger draws two even when Dispute is countered. On the
  other branch the Treasure funds a follow-up spell, reaching six gross draws.
- No dashboard, score or blind-review changes. Next test mana windows,
  target legality at resolution and negative cases for conditional bodies.
  Independent validation remains separate from the development fixtures.

## 2026-12-16 — Mana payment planning and battlefield entry

- The mechanics and spell labs can reserve mana for specified future costs. Allocation respects the unit's spending restriction and the source or spell type. Single actions prefer available colorless mana for generic costs among equally restricted units.
- Afflict into Dreadbore succeeds from BBRCC. An explicit reservation also finds a legal payment from BBRGU. The lab accepts modeled Planeswalker and Battle faces as battlefield objects. Lowercase commander identity works for mana abilities.
- Printed mana payment fails closed on unmodeled text. The spell lab still handles compiled additional costs through its validated cast path.
- Verified 18,432 small allocation cases against exhaustive enumeration. The public 244-case suite passes with no regressions. With PR #45 applied locally, it has 80 true positives and 5 false positives. Tests passed (321 combined, 3 skipped).
- Next evaluate which unmodeled clauses can safely allow a specific lab action. Reservations currently use the existing pool and do not simulate acquiring mana between payments.

## 2026-12-16 — Restricted mana lab

- [Replay](engine/benchmarks/MECHANICS_LAB.md) covers 32 faces with
  recognized spending restrictions. Eight have no unparsed lines.
- Eligible restricted mana is spent before unrestricted mana on ties.
  Real Oracle probes verify spell vs ability payment and reject illegal
  generic costs. Unknown conditions still block action execution.
- Isolated lab only. Next model mana windows, alternative payment orders
  and land searches. No changes to the blind evaluation or score.

## 2026-12-16 — Permit isolated actions alongside inert combat keywords

- First clause-influence slice on top of the mana planning branch. The lab records standalone combat keywords as unparsed while allowing unrelated noncombat actions. Standard basic-land mana and Equip reminders are recognized.
- Oracle replay across 33,500 legal faces found 351 mana faces without blocking text, up from 325. Verified Forest and Birds of Paradise on the same board, including summoning sickness. Kept Swiftfoot Boots and unmodeled cost modifiers behind the guard.
- Public validation passes with zero regressions. Offline pytest passed with 305 tests and three skips.
- Next model which individual actions unknown local abilities can affect. Keep broad rule modifiers blocked. Multi-face support remains a separate backlog item.

## 2026-12-16 — Optional activations and deferred equipment draws

- Leave complete, unsupported scry and damaging mana activations available for inspection while running separate modeled abilities. Adarkar Wastes can add colorless mana and Quandrix Campus can use its mana ability. Global modifiers and other unknown effects still block execution.
- Oracle replay across 33,500 legal faces increased mana faces without blocking text from 351 to 374. The scope change preserves the full printed spell guard.
- Skullclamp now queues its draw when a modeled permanent action causes a death. Ashnod's Altar mana arrives immediately. An activated draw resolves below any draw trigger caused by its sacrifice cost. Exile replacement prevents the death trigger.
- The public proof for the Altar and Skullclamp case (LD-038) now passes. All 244 public cases run with zero regressions. Offline pytest passed with 319 tests and three skips.
- Equip still resolves atomically and permanent actions in the spell lab still require an empty stack. Future scope work can model individual restrictions and priority.

## 2026-12-16 — Synergy event matching and blink downside

- Exclude artifact and historic lands from cast-only links. Artifact enters-the-battlefield events, historic land play and static artifact counts still accept those lands. Uthros Research Craft retains its artifact-land link through its artifact-count ability even though the cast trigger is printed first.
- An unconditional entry trigger exiling its controller's library no longer receives an ordinary positive blink link. Draw entry effects still do.
- LE-021, LE-022 and LE-024 moved from false positive to true negative. The 244-case public gate reports zero regressions. Offline pytest passed with 326 tests and three skips.
- Discard polarity needs cross-clause evidence. Bag of Holding and Necropotence print the same discard-to-exile trigger. Bag's linked recovery makes that effect contextual. Oracle checks also found real discard costs missing from the current supply channel. Preserve both facts when adding typed discard outcomes.

## 2026-12-16 — Card understanding benchmark v1

- [Antigravity handoff](docs/validation/ANTIGRAVITY_DRAW.md) and
  [benchmark](engine/benchmarks/DRAW_STUDY.md) on top of #31.
- Codex compared provider tags, a clause grammar, offline naive Bayes and
  hybrid fallback on 76 development cases. Hybrid fixed eight abstentions
  and introduced three false positives. Do not promote it yet.
- Antigravity owns blind review of 100 disjoint front-text groups and
  review of #30 and #31. Freeze the benchmark commit before seeing labels.
  Independent outcomes pending. No runtime, scoring or API change.

## 2026-12-16 — Sacrifice attribution after review #38 (fix/explicit-controller-sacrifice-links)

- Preserve shared and target-player sacrifice choices for inspection. Only explicit controller choices emit ordinary sacrifice supply and token demand. Opponent-only activation is represented in the API and excluded from controller signals.
- Replayed seven Oracle records. Avenger of Zendikar links to Ashnod’s Altar and Village Rites for creature tokens. Diabolic Edict, Innocent Blood and Gravelighter receive no such link.
- [Audit](engine/benchmarks/MECHANICS_AUDIT.md) separates 430 possible matches from 407 same-line providers. Shared abilities may still be useful. No score weights or blind labels changed.
- Local tests passed (271 passed, 3 skipped). With #39 applied locally, 292 passed and 3 skipped. Ruff and frontend build passed. Both combined Oracle reports reproduce byte for byte.
- Next review draw and life-gain attribution, replacement effects and payment planning separately. Keep the blind draw review independent.

## 2026-12-16 — Actor attribution review follow-up

- Removed broad sacrifice provider fallback. Front profiles expose grouped
  choices, shared activation and unparsed fragments. Opponent-only and
  ambiguous cases no longer promote the five reported controller outlets.
- [Updated audit](engine/benchmarks/MECHANICS_AUDIT.md) distinguishes
  same-line evidence from card-level provider hits. Creature sacrifice
  matches went from 517 to 430, including losses on valid complex costs.
  Rebuild optional profile snapshots. Review multiple payments and qualified
  costs before expanding coverage. Blind draw study remains frozen.

## 2026-12-16 — First typed sacrifice choices

- Follow-up to #30. [Updated audit](engine/benchmarks/MECHANICS_AUDIT.md)
  covers choice groups and actor restrictions. 44 additional matching
  sacrifice-provider records. Three known misses resolved, eight remain
  across both diagnostic sets. No rating or simulator changes.
- Rebuild optional snapshots. Next validate unseen alternative costs and
  distinguish controller, target player and opponent for draw. Keep the
  grouped decision intact when implementing payments and death events.

## 2026-12-16 — Oracle mechanics audit supersedes the earlier pause

- Started from merged main 596d3a0. [Audit, limitations and reproduction](engine/benchmarks/MECHANICS_AUDIT.md).
  All 39,414 records processed. Among 32,654 Commander-legal records, 15,358
  have text signals and 466 compile at least one extended lab effect.
  Neither count is a correctness score.
- 11 missing roles across 31 targeted and 60 sampled checks. Review the labels
  independently, especially optional sacrifices and indirect providers.
  Six equipment scenarios are isolated reference cases. No scoring or API change.
- Next implement typed costs, actor and target choices, then token stats,
  modifiers and death transitions. Validate on new cases before R5 work.

## Session paused 2026-12-16 — resume here

- Work saved in draft [#27](https://github.com/NoBodyEpic15/MTGRanking/pull/27)
  on `feat/two-turn-mana-and-entry-events`, based on #26. Implementation
  commit `70623a51`. No merge performed. Wait for joint review.
- Local checks passed. Branch tests 131 passed, 3 skipped. Temporary combined
  workspace 170 passed, 3 skipped. Ruff and calibration passed. The previous
  trigger study reproduced byte for byte. GitHub CI was still running when
  work stopped. Check the latest head and any new Antigravity changes first.
- Resume with the protection experiment below. No implementation started
  for that experiment. Keep the timing results experimental.

## Two-turn land planning — Antigravity handoff

- Draft on top of #26. Offline only. API, dashboard and power weights unchanged.
- [Protocol and two paired runs](engine/benchmarks/HORIZON.md) across 142 precons.
  Earlier commander casts (+3.46 and +3.55 percentage points by T4) largely
  converge by T8. Interaction counts stay flat. Avoid a scoring bonus.
- Regression checks from engine include `python -m pytest -q` and
  `python -m benchmarks.calibrate --check`. Run Ruff from the repo root.
- Next compare holding protection against spending out under identical
  targeted removal, creature wipe and no-disruption starts. Track recovery
  and tempo cost before using this pilot outside the lab.

## Sequencing lab — follow-up for Antigravity

- [Study, commands and limitations](engine/benchmarks/TRIGGER_STUDY.md). New offline TriggerPilot records cast order, source paths and effect amounts. Optional lookahead reserves mana for up to three spells. Existing dashboard, ratings and API remain unchanged.
- 39 of 142 accepted decks had a recognized listener. In 19,968 paired starts, reordering gained 137 first interactions by turn eight without disruption and 206 under a scripted turn-five wipe. Three-name chains stayed at six starts per policy per scenario, all on the same deck.
- Review Quick Draw trial 32 and Raining Cats and Dogs trial 180. Keep R5 disconnected. Next priority is broader verified trigger coverage and independent tests for invalid casts, costs and replacement effects.
- Based directly on main. Can be reviewed separately from #20–25. Local integration with those six changes passed 157 tests with three database skips.

## Scoring and simulation lab

- PRs #4–#6 merged. Static scoring remains the live reference. The dashboard shows vectorized simulation alongside it.
- Power uses the reported six weights. Exact combo credit depends on outcome and shared pieces. A missing payoff role yields unknown coverage.
- [V2 study](engine/benchmarks/V2.md) covers the optional sequenced engine, 133 accepted public precons and a four-seat pressure test. [Historical findings](engine/benchmarks/RESEARCH.md) predate the formula change.

## 2026-12-15 — Oracle catalog request batching

- Both deck import and analysis now batch exact PostgreSQL names and Oracle IDs in one query per nonempty deck. The request snapshot is discarded afterwards. Front-face and fuzzy fallbacks still query the full catalog.
- A 100-entry test checks the query count with a cursor double. PostgreSQL CI checks match parity. No production latency measurements yet.
- Keep bulk Oracle files outside Git. Use the existing local-file sync for reproducible imports and include matching Oracle tags when comparing with production.

## Open Issues & Safe Parallel Tasks

1. Check Spacecraft and Vehicle subtype validation against current commander rules. Review excluded reference lists.
2. Expand payoff detection with enriched tags and measure role coverage separately from success.
3. Validate timing against held-out real games before using the experimental models in ranking. Add real combat and combo resolution before interpreting multiplayer finishes.

## 2026-12-15 — Card intelligence and strategy evidence

- Added front-face card signals, directed links and commander themes to the optional analysis payload and TypeScript contract. Dashboard work remains separate.
- [Reproducible audit and UI handoff](engine/benchmarks/INTELLIGENCE.md) cover 133 precons and 695 matched substitutions. 79 decks reached the commander threshold.
- Keep scoring and simulator payoffs unchanged pending independent theme labels, review of false matches and validation of playable sequences.

## 2026-12-15 — Commander eligibility and event signals (V3)

- Added event sources, printed restrictions and distinct full-party assignment. No API shape, score, bracket or simulator changes.
- [Updated audit](engine/benchmarks/INTELLIGENCE.md) finds commander themes in 103 of 133 precons. Original support exceeds substituted support in 507 of 695 comparisons. Broad themes also match 272 substitutions.
- Next investigate the 24 lower-support comparisons, missing command-zone conditions and independent theme labels before using these signals for ranking.

## 2026-12-15 — Reusable printed card knowledge

- Added bounded profile reuse and an optional offline snapshot on top of R4. [Build, verification and timings](engine/benchmarks/CARD_KNOWLEDGE.md) cover all 39,414 Oracle records. No bulk files in Git.
- Keep the optional file disabled until memory and first-load latency are measured. No scoring or UI change.

## 2026-12-15 — R4 inspector attributes

- Added front-face mana, timing, tap-cost relevance, restriction excerpts and isolated reverse-face signals using the existing TypeScript fields.
- [Oracle audit](engine/benchmarks/PROFILE_ATTRIBUTES.md) describes coverage and remaining gaps. Only use these attributes for inspection pending further validation.

## 2026-12-15 — Explainable Deck Analysis & Reusable Card Inspector (`feat/explainable-dashboard-and-card-inspector`)

- Added reusable [`MetricExplainer`](frontend/src/components/MetricExplainer.tsx) popovers (measuring criteria, rationale, formula, evidence, and limitations) across hero score/bracket cards, analytical pillars, Card Intelligence signals, and unopposed simulation telemetry without inventing metrics or duplicating scoring coefficients.
- Added [`AnalysisExplainabilityPanel`](frontend/src/components/AnalysisExplainabilityPanel.tsx) (observed strengths, vulnerabilities, resolution/intelligence/combo/simulation coverage & limits) and [`StrategyIntelligenceCard`](frontend/src/components/StrategyIntelligenceCard.tsx) surfacing `DeckAnalyzeResponse.intelligence` commander-anchored themes separately from secondary candidates with expandable Oracle link evidence and truncation/skipped indicators.
- Built [`CardInspectorDrawer`](frontend/src/components/CardInspectorDrawer.tsx) + pure [`cardInspector`](frontend/src/lib/cardInspector.ts) / [`intelligence`](frontend/src/lib/intelligence.ts) helpers and wired clickable card inspection across hero commanders, Game Changers, anti-synergy flags, strategy chips, combo pieces, advisor targets, Math Drawer rows, and `DecklistExplorer`.

## 2026-12-15 — R3 complete link query

- Added POST /api/v1/intelligence/links, exact per-theme preview counts and TypeScript contracts. [Usage](engine/benchmarks/INTELLIGENCE.md#r3-link-query) includes chaining and pagination semantics.
- Antigravity can connect SynergyExplorer to the new endpoint for truncated decks. Existing analysis still returns 120 links at most. Scores are unchanged.

## 2026-12-15 — Interactive Synergy Explorer (`feat/interactive-synergy-explorer`)

- Built [`SynergyExplorer`](frontend/src/components/SynergyExplorer.tsx), [`SynergyGraphCanvas`](frontend/src/components/SynergyGraphCanvas.tsx), and pure indexer [`synergy`](frontend/src/lib/synergy.ts) operating strictly on `DeckAnalyzeResponse.intelligence` without computing synthetic synergy scores.
- Supports Ego-Graph focused card inspection (`Enabled By` incoming vs `Supports` outgoing), concentric network overview (up to 32 nodes with overflow notice), keyboard-accessible expandable List View with provider/recipient Oracle evidence, and neutral **Limited Detected Support** cards list.
- Explicitly separates **Confirmed Combos**, **Potential Mechanical Synergy**, **Conditional Lens Interactions**, and **Missing / Insufficient Evidence** (including 2-hop potential mechanical chains and explicit link-truncation warnings), integrated via workspace tabs in [`App.tsx`](frontend/src/App.tsx).

## 2026-12-15 — Simulation Explorer (`feat/simulation-explorer`)

- Built [`SimulationExplorer`](frontend/src/components/SimulationExplorer.tsx) and pure derivation helpers [`simulation.ts`](frontend/src/lib/simulation.ts) surfacing Turn-by-Turn Goldfish Mana Quartiles (`P25 / Mean / P75` vs 1 land/turn baseline) and T1–T10 numeric breakdown table.
- Visualizes Opening Hand Consistency (keepable `2–4` lands vs free mulligan redraws), Turn-5 Land Failure Breakdown (`<3` Mana Screw / `3–6` Balanced / `7+` Flood), Commander & Lens Payoff reach timing (preserving `Unavailable` vs `0.0% (0 hits)` vs `Unknown` distinctions), Analytical Hypergeometric Color Fixing reference, and transparent `GoldfishSimulator` v1 assumptions/limitations.
- Added typed, zero-placeholder extensible future scenario slots (`FUTURE_SIMULATION_SCENARIOS`) for interaction, boardwipe recovery, commander tax stress, combat development, combo assembly, and multiplayer pods, wired via the lazy-loaded `Simulation` workspace tab in [`App.tsx`](frontend/src/App.tsx) and [`ChartsSection.tsx`](frontend/src/components/ChartsSection.tsx).

## 2026-12-15 — Local-First Deck History & Version Management (`feat/deck-history-local-storage`)

- Built [`historyStorage.ts`](frontend/src/lib/historyStorage.ts) persisting up to 50 privacy-friendly snapshots locally in `localStorage` (`mtgranking.deck_history.v1`) with no accounts, storing deck/version metadata, timestamps, `#deckHash`, live `engineVersion`, reconstructed plain-text decklist (`reconstructDecklistText`), and full `DeckAnalyzeResponse` payloads plus validated JSON import/export and quota error handling.
- Built [`DeckHistoryView`](frontend/src/components/DeckHistoryView.tsx) with commander-lineage progression tables, engine-version mismatch badges, inline metadata editing, **Open Analysis**, **Restore List** (into [`ImportPanel`](frontend/src/components/ImportPanel.tsx)), single/full JSON export/import, and two-step Clear All protection.
- Added inline **Save Snapshot** action in [`ScoreHeroBanner`](frontend/src/components/ScoreHeroBanner.tsx) and header/workspace access in [`App.tsx`](frontend/src/App.tsx), including a live-engine re-analyze prompt when viewing a historical snapshot from an older engine version.

## 2026-12-15 — Advanced Deck Comparison (`feat/advanced-deck-comparison`)

- Built pure comparison engine [`deckCompare.ts`](frontend/src/lib/deckCompare.ts) calculating added/removed cards across Command Zone and 99, 6-pillar deltas, Raw/Effective mana curve overlays, Game Changer & Bracket deltas, Strategy & Lens shifts, Commander Spellbook combo diffs, null-safe Goldfish metric comparisons, and neutral Trade-Off Highlights without declaring an automatic winner.
- Built [`DeckComparisonView`](frontend/src/components/DeckComparisonView.tsx) supporting dual deck loading (Active Deck, Saved Snapshot, Calibrated Sample, or Paste/URL), A ↔ B swap, engine-version mismatch warnings, Monte Carlo sampling-noise uncertainty notices, interactive Recharts pillar/curve/simulation overlays, and deck-scoped card inspection.
- Wired `Compare` workspace tab and header navigation in [`App.tsx`](frontend/src/App.tsx) plus direct **Compare Selected**, **Compare Latest 2**, and **Compare vs Active** triggers in [`DeckHistoryView`](frontend/src/components/DeckHistoryView.tsx).

## 2026-12-15 — Performance, Caching, Accessibility & QA (`feat/frontend-perf-a11y-qa`)

- Added bounded 12-entry LRU analysis cache ([`analysisCache.ts`](frontend/src/lib/analysisCache.ts)) and [`analyzeDeckCached`](frontend/src/lib/api.ts) cutting repeated sample/comparison lookups from ~390–568 ms API latency down to ~0 ms client cache hits with an explicit **Re-run fresh** toggle in [`App.tsx`](frontend/src/App.tsx).
- Memoized card-lookup/grouping passes in [`DecklistExplorer`](frontend/src/components/DecklistExplorer.tsx), comparison diffs in [`DeckComparisonView`](frontend/src/components/DeckComparisonView.tsx), and derived deck arrays in [`App.tsx`](frontend/src/App.tsx).
- Hardened product resilience & accessibility: added [`ViewErrorBoundary`](frontend/src/components/ViewErrorBoundary.tsx) around lazy routes, global `:focus-visible` outlines and `overflow-x: clip` in [`index.css`](frontend/src/index.css), an inline SVG favicon in [`index.html`](frontend/index.html) (eliminating `/favicon.ico` 404), and fixed mobile (`375px`) wrapping/overflow in header, sample cards, and comparison selects.
- Added Node 22 native unit tests ([`helpers.test.ts`](frontend/tests/helpers.test.ts), `npm run test` — 5/5 passing) and completed FastAPI `TestClient` + Desktop (`1440×900`) / Mobile (`375×812`) browser QA.

## 2026-12-15 — Architecture Roadmap & Codex Backend Capability Requests (`docs/architecture-roadmap-and-backend-requests`)

- Audited the end-to-end codebase against the nine-part long-term vision and published [`ARCHITECTURE_ROADMAP.md`](docs/ARCHITECTURE_ROADMAP.md), [`BACKEND_CAPABILITY_REQUESTS.md`](docs/BACKEND_CAPABILITY_REQUESTS.md), and a [`README.md`](README.md) roadmap link (`R1–R5` typed backend extension contracts).

## 2026-12-15 — R1–R5 Frontend Readiness & CI Hardening (`feat/r1-r5-frontend-ready-and-ci`)

- Hardened [`.github/workflows/ci.yml`](.github/workflows/ci.yml) to run `python -m benchmarks.calibrate --check` in the engine job and `npm run test` before `typecheck` / `build` in the frontend job, and updated [`ARCHITECTURE_ROADMAP.md`](docs/ARCHITECTURE_ROADMAP.md) §5.2 to accurately reflect existing `postgres:16-alpine` CI test coverage.
- Extended [`api.ts`](frontend/src/types/api.ts), [`simulation.ts`](frontend/src/lib/simulation.ts), [`deckCompare.ts`](frontend/src/lib/deckCompare.ts), [`cardInspector.ts`](frontend/src/lib/cardInspector.ts), and [`historyStorage.ts`](frontend/src/lib/historyStorage.ts) with strictly optional, zero-placeholder support for backend requests `R1` (`EventCurveSummary` checkpoints + 95% Wilson sampling CIs), `R2` (`engine_version`, `formula_version`, `combos_status`), `R3` (`untruncated_edge_count`, `truncated_link_count`), `R4` (Card Intelligence V3+ attributes), and `R5` (stress-test diagnostic `scenarios`).
- Updated [`SimulationExplorer`](frontend/src/components/SimulationExplorer.tsx), [`DeckComparisonView`](frontend/src/components/DeckComparisonView.tsx), [`AnalysisExplainabilityPanel`](frontend/src/components/AnalysisExplainabilityPanel.tsx), [`StrategyIntelligenceCard`](frontend/src/components/StrategyIntelligenceCard.tsx), [`CardInspectorDrawer`](frontend/src/components/CardInspectorDrawer.tsx), [`DeckHistoryView`](frontend/src/components/DeckHistoryView.tsx), and [`App.tsx`](frontend/src/App.tsx) to auto-activate each capability cleanly as backend PRs land while preserving honest unknown/awaiting states beforehand.

## 2026-12-15 — Report Export, Print Stylesheet & History Storage UX (`feat/report-export-and-ux-polish`)

- Added pure Markdown export formatters in [`reportExport.ts`](frontend/src/lib/reportExport.ts) (`formatDeckAnalysisMarkdown`, `formatDeckComparisonMarkdown`, `buildSafeReportFilename`) preserving neutral trade-off framing, explicit combo unavailability warnings, R1 EventCurve Wilson CIs, and non-win-rate goldfish disclaimers.
- Wired **Copy .md**, **Download .md**, and **Print / PDF** actions inside [`ScoreHeroBanner`](frontend/src/components/ScoreHeroBanner.tsx) and [`DeckComparisonView`](frontend/src/components/DeckComparisonView.tsx), paired with high-contrast `@media print` rules in [`index.css`](frontend/src/index.css) and `print:hidden` navigation/chrome in [`App.tsx`](frontend/src/App.tsx).
- Added UTF-8 `localStorage` usage estimation (`estimateHistoryStorageUsage`) in [`historyStorage.ts`](frontend/src/lib/historyStorage.ts) plus a live quota meter bar and one-click **Copy List** button per snapshot in [`DeckHistoryView`](frontend/src/components/DeckHistoryView.tsx), covered by Node 22 tests in [`helpers.test.ts`](frontend/tests/helpers.test.ts).





## 2026-12-15 — Analysis API requests R1 and R2

- Return cumulative commander and eligible payoff events for all simulated turns, including waiting time, median and pointwise Wilson intervals. Unmodeled payoff events remain null. Intervals describe Monte Carlo sampling only.
- Expose the configured engine version, scoring formula identifier 2.0.0 and combo lookup status. No weights or rating behavior changed. Frontend types already landed on main.

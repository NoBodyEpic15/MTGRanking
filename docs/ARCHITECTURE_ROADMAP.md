# MTGRanking — Architecture Roadmap & 9-Part Vision Audit

This document evaluates the current **MTGRanking** platform (`main` plus Frontend Priorities 1–7) against our shared nine-part long-term vision and establishes a coordinated roadmap between **Frontend/Product (Antigravity)** and **Core Analysis/Simulation Engine (Codex)**.

---

## 1. Existing Capabilities Matrix

| Architectural Layer | Backend (`engine/`, `database/`) — Implemented | Frontend (`frontend/`) — Implemented |
|---|---|---|
| **Ingestion & Resolution** | Text parser (Moxfield/Archidekt/MTGO), Archidekt API importer, Moxfield client with `MOXFIELD_USER_AGENT` & structured Cloudflare 502 fallback, PostgreSQL + offline 248-card Scryfall catalog + trigram fallback, Commander legality validator (`validator.py`). | Unified URL/text `ImportPanel`, inline legality & unresolved card notices, automatic Moxfield block fallback to Paste tab, 3 curated offline sample decks. |
| **Card Intelligence** | Front-face conservative signal extraction (`provides` / `uses` with explicit `controller` sacrifice actors from PR #40, `sacrifice_choices`, `unparsed_sacrifices`, V3 timing/color/back-face attributes, and experimental PR #37/#39 `spells.py` + `targeting.py`). | Reusable [`CardInspectorDrawer`](../frontend/src/components/CardInspectorDrawer.tsx) displaying `provides`/`uses` signals, PR #40 sacrifice actor badges, parser abstentions, verbatim evidence, oracle text, DFC image flip, and V3+ attribute cards. |
| **Commander Intelligence & Lenses** | Rule-based DNA detector + `commander_overrides.json` across 5 core lenses (`POLYMORPH_CHEAT_LENS`, `GRAVEYARD_ENGINE_LENS`, `COST_REDUCTION_LENS`, `COMMAND_ZONE_VALUE_LENS`, `STAX_CONTROL_LENS`); card-level `eCMC` & anti-synergy classification (`lenses/`). | `CommanderLensCard`, Raw vs. Effective `eCMC` comparison chart, Enabler/Payoff/Anti-Synergy inspector tabs, and conditional role tags inside `CardInspectorDrawer` and `SynergyExplorer`. |
| **Mechanical Synergy & Combos** | Commander-anchored & secondary strategy detection (`strategy.py`), `120`-link preview + untruncated paginated `POST /api/v1/intelligence/links` (`200`/page + cross-page `two_hop_chains`), Commander Spellbook lookup (`find-my-combos`) with PostgreSQL `combo_cache`, core deduplication (`combo_quality.py`). | `StrategyIntelligenceCard`, interactive [`SynergyExplorer`](../frontend/src/components/SynergyExplorer.tsx) (live paginated `POST /api/v1/intelligence/links`, historical-snapshot lock, Ego-Graph + Concentric Overview + Keyboard List View + Limited Support + server 2-hop chains + 4-category evidence separation). |
| **Simulation Engine** | Decoupled `BaseSimulator`, vectorized NumPy `GoldfishSimulator` (1,000 runs, T1–T10 quartiles, `EventCurve` checkpoints & 95% Wilson CIs, 1 free mulligan keeping 2–4 lands, screw/flood, commander/payoff reach); offline `SequencedSimulator`, `mechanics_lab`, `spell_lab`, and 4-seat `table.py`. | Sidecar Goldfish chart + [`SimulationExplorer`](../frontend/src/components/SimulationExplorer.tsx) (T1–T10 quartile chart & numeric table, `EventCurve` checkpoints + 95% Wilson CIs, opening-hand/screw/flood bars, modeled roles, assumptions checklist, and typed `planned` Future Scenario Slots with zero fake stats). |
| **Three-Layer Scoring & Brackets** | Reconciled 6-pillar scoring (`power_rating = round(sum(score * weight))`, static speed reference kept active), `engine_version`/`formula_version`/`combos_status` provenance, Dec 2026 WotC Brackets (`wotc_brackets.json`, 59 Game Changers, `Sol Ring` exempt), Mismatch alerts, Improvement Advisor. | `ScoreHeroBanner`, `AnalysisExplainabilityPanel` (strengths, vulnerabilities, provenance, coverage & limits), `MetricExplainer` (`?`) popovers, clickable 6-axis Radar, `TransparentMathDrawer` dynamic reconciliation. |
| **Comparison, History, Perf & Validation** | Health endpoint (`engine_version`), sample endpoint, `Dockerfile`, `render.yaml`, Supavisor SSL/pooler DB wiring, weekly Scryfall GitHub Action, independent 5-level [`validation/`](../engine/benchmarks/validation/README.md) CI gate. | Local-first [`DeckHistoryView`](../frontend/src/components/DeckHistoryView.tsx) (`localStorage`, JSON import/export, `engineVersion`/`formulaVersion` mismatch alerts), [`DeckComparisonView`](../frontend/src/components/DeckComparisonView.tsx) (95% Wilson CI significance & neutral Trade-Off Highlights), bounded 12-entry LRU cache, `ViewErrorBoundary`, `375px` responsive layout, Vercel config. |

---

## 2. Remaining Frontend & Platform Capabilities (R1–R4 Complete)

- **Implemented & Live-Verified (`main`):** **R1** (`EventCurve` horizon checkpoints + 95% Wilson CIs), **R2** (`combos_status` + `engine_version`/`formula_version`), **R3** (paginated `POST /api/v1/intelligence/links` with historical snapshot lock), and **R4** (V3+ attributes, `sacrifice_choices`, parser abstentions).
1. **Stress-Test & Multiplayer Views (Deferred to R5):** `SimulationExplorer` reserves typed UI slots for disruption, boardwipe recovery, commander tax recasts, combat development, combo assembly, and 4-seat multiplayer pods, gated cleanly behind card-understanding P0/P1 fixes and real game calibration ([`CODEX_NEXT_ACTIONS.md`](./validation/CODEX_NEXT_ACTIONS.md)).
2. **Optional Shareable Analysis Links / Workspace Export:** Snapshots export/import cleanly as JSON/Markdown locally, while URL-shareable read-only report permalinks remain a future enhancement.
3. **Automated CI Browser Component / E2E Regression Suite:** Unit coverage exists for TS helper modules (`frontend/tests/helpers.test.ts`) alongside manual live Chromium QA; headless Playwright in GitHub Actions remains optional future work.

---

## 3. Missing Backend Capabilities

Grounded directly in [`engine/benchmarks/V2.md`](../engine/benchmarks/V2.md), [`engine/benchmarks/INTELLIGENCE.md`](../engine/benchmarks/INTELLIGENCE.md), [`docs/validation/CODEX_NEXT_ACTIONS.md`](./validation/CODEX_NEXT_ACTIONS.md), and [`engine/app/api/analyze.py`](../engine/app/api/analyze.py):

1. **Empirical Validation & Calibration Against Recorded Commander Games:** Current scoring uses the static `Effective Speed` formula (`simulation_metrics=None`) because `V2.md` explicitly warns live timing calibration awaits held-out real game records and independent human archetype labels (`INTELLIGENCE.md`), and P0/P1 mechanics fixes must land first.
2. **Sequenced Color, Draw, Tutor & Combo Simulation in Live API:** `GoldfishSimulator` v1 ignores colored pip sequencing, MDFC land back faces, draw spells, tutors, rituals, and Spellbook combo assembly (`avg_combo_assembly_turn = null`, `color_hit_rate_t3 = null`). Experimental `SequencedSimulator`, `mechanics_lab`, and `spell_lab` remain offline CLI modules pending exact mana-window solving and clause-safety expansion.
3. **Card Intelligence Clause Hygiene, Multi-Face & Typed Effect IR (P0–P1):** See [`CODEX_NEXT_ACTIONS.md`](./validation/CODEX_NEXT_ACTIONS.md) and [`engine/benchmarks/validation/README.md`](../engine/benchmarks/validation/README.md) for the exact measured precision/recall gaps on replacement doublers (`"instead"`), `\blifelink\b`, `OTHER` opponent clause splitting, `"Any opponent may activate"`, `split`/`adventure` faces, and typed conflict detection.
4. **Offline / Catalog Tag Parity & Subtype Edge Cases:** Offline catalogs without Scryfall Tagger enrichment hit lower payoff recognition (`23/133` precons), and `validator.py` still has open checks for Spacecraft/Vehicle commanders before em dashes (`PROGRESS.md`).

---

## 4. API Extension Status (R1–R5)

Detailed schemas & guardrails live in [`docs/BACKEND_CAPABILITY_REQUESTS.md`](./BACKEND_CAPABILITY_REQUESTS.md):
- **R1 (`EventCurve` + 95% Wilson CIs):** Implemented & live-verified.
- **R2 (`combos_status` + `engine_version`/`formula_version`):** Implemented & live-verified.
- **R3 (`POST /api/v1/intelligence/links` paginated query + strategy truncation counts):** Implemented & live-verified.
- **R4 (V3+ enriched `colors_produced`, `activation_speed`, `summoning_sick_relevant`, `sacrifice_choices`, `unparsed_sacrifices`, `back_face_signals`):** Implemented & live-verified.
- **R5 (Opt-in `SequencedSimulator` stress-test & 4-seat multiplayer endpoints):** **Deferred** until card-understanding P0/P1 fixes pass [`engine/benchmarks/validation/`](../engine/benchmarks/validation/README.md) and recorded game calibration is ready.

---

## 5. Technical Debt

1. **Synchronous `/analyze` Critical Path:** `POST /api/v1/analyze` currently executes DB/sample resolution, synchronous external Commander Spellbook HTTP requests (up to timeout latency), lens evaluation, static scoring, Card Intelligence, and 1,000 NumPy Monte Carlo trials serially inside one request handler (`engine/app/api/analyze.py`).
2. **PostgreSQL Integration Tests Skipped Locally:** 3 PostgreSQL integration tests skip locally when `DATABASE_URL` is absent (`.github/workflows/ci.yml` provisions `postgres:16-alpine` plus `pytest -v`, `calibrate --check`, `benchmarks.validation.runner --summary --check-baseline`, and `frontend` tests/typecheck/build).
3. **Starlette `httpx2` Deprecation Warning:** Running `pytest` emits Starlette's `httpx` deprecation warning in `TestClient`; upgrading/pinning when Starlette/FastAPI versions align will silence CI noise.
4. **In-Repo Offline Catalog Size vs Richness:** `engine/app/api/samples.py` maintains an offline catalog for the 3 demo decks; keeping its fields synced with new `oracle_tags` or DFC updates requires discipline.
5. **Browser `localStorage` Ceiling (`~5 MB`):** `historyStorage.ts` caps snapshots at 50 entries and handles `QuotaExceededError` cleanly alongside a live storage meter. Long-term deduplication (compact decklist + summary metrics or IndexedDB) remains future scale work.

---

## 6. Potential Architectural Bottlenecks

1. **Global `120`-Link Truncation Cap in `inspect_deck()`:** Commander-adjacent links are prioritized (`INTELLIGENCE.md`), which guarantees commander context but can hide non-commander 2-card/3-card support loops in 100-card decks with dense artifact or sacrifice graphs.
2. **Cold External Spellbook Latency & Reliability:** Live `find-my-combos` calls during `/analyze` dominate p95 latency on uncached decks and degrade bracket accuracy whenever Spellbook is unreachable or throttled.
3. **Simulation Compute Scaling Under Stress / Multiplayer Workloads:** Running `GoldfishSimulator` takes ~50–100 ms for 1,000 trials in NumPy, whereas `SequencedSimulator` (pure Python turn loops) and 4-seat `table.py` runs take orders of magnitude longer (`256`–`2,000` trials offline). Exposing them live without background async workers, configurable fast budgets, or separate opt-in endpoints would stall HTTP worker threads.

---

## 7. Opportunities & Architectural Critiques (Proposed Alternatives)

### Critique 1 — `combo_warning` String Overloads Control Flow
- **Current Design:** When Commander Spellbook fails, `analyze.py` returns `combos=ComboLookupResponse(deck_hash=...)` (all zeros) alongside `combo_warning: str | None`.
- **Why It Risks Misinterpretation:** Any consumer (UI card, export script, deck comparison, or downstream optimizer) inspecting `combos.total_exact_combos === 0` without also checking `combo_warning` mistakes an upstream outage for "verified zero combos" — which affects Official WotC Bracket confidence too.
- **Proposed Alternative:** Keep `combos` backward-compatible while adding an explicit enum `combos_status: Literal["ok", "cached", "unavailable", "skipped"]` directly on `DeckAnalyzeResponse` (see **R2**).

### Critique 2 — Missing Engine & Formula Provenance on `/analyze` Responses
- **Current Design:** `engine_version` is only exposed on `GET /api/health` (`health.py`), not on `POST /api/v1/analyze`.
- **Why It Limits Trust & Versioning:** Saved history snapshots (`DeckHistoryView`) and side-by-side comparisons (`DeckComparisonView`) rely on capturing `health.version` out-of-band, which is null if `/health` wasn't queried or stale across rolling API deploys.
- **Proposed Alternative:** Return `engine_version` and `formula_version` directly on every `DeckAnalyzeResponse` (plus `ruleset_version` already present on `OfficialBracketReport`).

### Critique 3 — Full Edge Serialization vs On-Demand Card-Scoped Link Queries
- **Current Design:** `analyze.py` embeds up to 120 directed `links` inside `DeckAnalyzeResponse.intelligence`. Raising the cap to "all links" could inflate JSON payloads in dense token/artifact decks (`500–1,500+` directed pairs).
- **Proposed Alternative:** Keep the compact `links` preview + `total_links` on `/analyze` for instant initial load, and add a dedicated `POST /api/v1/intelligence/links` query endpoint filtered by `card_name` or `archetype` (see **R3**). That lets `SynergyExplorer`'s Ego-Graph inspect *every* incoming/outgoing relationship for any selected card with near-zero payload bloat on `/analyze`.

### Critique 4 — Conditional Average Turn Without Fixed-Horizon Probabilities & Intervals
- **Current Design:** `AnalyzeSimulationPayload` exports `commander_cast_rate` (window reach) and `avg_commander_cast_turn` (mean among hits), omitting fixed-turn cutoffs and sampling intervals even though `engine/app/simulator/events.py` (`EventCurve`) already implements `by(turn)`, `interval(turn)`, `waiting_turns`, and `median`!
- **Why It Matters Statistically:** Comparing conditional averages (`avg_commander_cast_turn`) between two decks can be misleading when reach differs (a slow deck that rarely hits before T10 can show a deceptively similar conditional mean), and users cannot tell whether a `2%` difference at 1,000 runs is real or Monte Carlo variance.
- **Proposed Alternative:** Surface `EventCurve` fixed-horizon checkpoints (`by_t4`, `by_t5`), restricted `waiting_turns`, `median_turn`, and 95% Wilson CIs directly on `/analyze` (see **R1**).

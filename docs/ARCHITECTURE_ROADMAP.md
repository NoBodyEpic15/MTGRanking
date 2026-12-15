# MTGRanking — Architecture Roadmap & 9-Part Vision Audit

This document evaluates the current **MTGRanking** platform (`main` plus Frontend Priorities 1–7) against our shared nine-part long-term vision and establishes a coordinated roadmap between **Frontend/Product (Antigravity)** and **Core Analysis/Simulation Engine (Codex)**.

---

## 1. Existing Capabilities Matrix

| Architectural Layer | Backend (`engine/`, `database/`) — Implemented | Frontend (`frontend/`) — Implemented |
|---|---|---|
| **Ingestion & Resolution** | Text parser (Moxfield/Archidekt/MTGO), Archidekt API importer, Moxfield client with `MOXFIELD_USER_AGENT` & structured Cloudflare 502 fallback, PostgreSQL + offline 248-card Scryfall catalog + trigram fallback, Commander legality validator (`validator.py`). | Unified URL/text `ImportPanel`, inline legality & unresolved card notices, automatic Moxfield block fallback to Paste tab, 3 curated offline sample decks. |
| **Card Intelligence** | Front-face conservative signal extraction (`provides` / `uses` with verbatim Oracle/type/keyword `evidence`), V3 event channels & printed commander eligibility rules (`signals.py`, `requirements.py`). *Experimental diagnostic only.* | Reusable [`CardInspectorDrawer`](../frontend/src/components/CardInspectorDrawer.tsx) displaying `provides`/`uses` signals, verbatim evidence, oracle text, DFC image flip, and a reserved `futureV3Metadata` extension slot. |
| **Commander Intelligence & Lenses** | Rule-based DNA detector + `commander_overrides.json` across 5 core lenses (`POLYMORPH_CHEAT_LENS`, `GRAVEYARD_ENGINE_LENS`, `COST_REDUCTION_LENS`, `COMMAND_ZONE_VALUE_LENS`, `STAX_CONTROL_LENS`); card-level `eCMC` & anti-synergy classification (`lenses/`). | `CommanderLensCard`, Raw vs. Effective `eCMC` comparison chart, Enabler/Payoff/Anti-Synergy inspector tabs, and conditional role tags inside `CardInspectorDrawer` and `SynergyExplorer`. |
| **Mechanical Synergy & Combos** | Commander-anchored & secondary strategy detection (`strategy.py`), directed link builder (`limit=120`, commander-adjacent prioritized), Commander Spellbook lookup (`find-my-combos`) with PostgreSQL `combo_cache`, core deduplication (`combo_quality.py`). | `StrategyIntelligenceCard`, interactive [`SynergyExplorer`](../frontend/src/components/SynergyExplorer.tsx) (Ego-Graph + Concentric Overview + Keyboard List View + Limited Support cards + 2-hop chains + explicit 4-category evidence separation). |
| **Simulation Engine** | Decoupled `BaseSimulator`, vectorized NumPy `GoldfishSimulator` (1,000 runs, T1–T10 quartiles, 1 free mulligan keeping 2–4 lands, screw/flood, commander/payoff reach); experimental `EventCurve`, `SequencedSimulator` stress tests & 4-seat `table.py` (offline CLI only). | Sidecar Goldfish chart + [`SimulationExplorer`](../frontend/src/components/SimulationExplorer.tsx) (T1–T10 quartile chart & numeric table, opening-hand/screw/flood bars, modeled roles, assumptions checklist, and typed `planned` Future Scenario Slots with zero fake stats). |
| **Three-Layer Scoring & Brackets** | Reconciled 6-pillar scoring (`power_rating = round(sum(score * weight))`, static speed reference kept active), `deckbuilding_score`, Dec 2026 WotC Brackets (`wotc_brackets.json`, 59 Game Changers, `Sol Ring` exempt), Mismatch alerts, Improvement Advisor. | `ScoreHeroBanner`, `AnalysisExplainabilityPanel` (strengths, vulnerabilities, coverage & limits), `MetricExplainer` (`?`) popovers, clickable 6-axis Radar, `TransparentMathDrawer` dynamic reconciliation. |
| **Comparison, History, Perf & Ops** | Health endpoint (`engine_version`), sample endpoint, `Dockerfile`, `render.yaml`, Supavisor SSL/pooler DB wiring, weekly Scryfall GitHub Action. | Local-first [`DeckHistoryView`](../frontend/src/components/DeckHistoryView.tsx) (`localStorage`, JSON import/export, engine mismatch alerts), [`DeckComparisonView`](../frontend/src/components/DeckComparisonView.tsx) (side-by-side diffs & neutral Trade-Off Highlights), bounded 12-entry LRU cache, `ViewErrorBoundary`, `375px` responsive layout, Vercel config. |

---

## 2. Missing Frontend Capabilities

1. **Statistical Uncertainty Ribbons (`EventCurve`):** `SimulationExplorer` and `DeckComparisonView` cannot yet plot fixed-horizon cumulative cast curves (`By T4`, `By T5`) or 95% Wilson score confidence intervals until exported by `/analyze`.
2. **Stress-Test & Multiplayer Views (Interactive Consumption):** `SimulationExplorer` reserves typed UI slots for disruption, boardwipe recovery, commander tax recasts, combat development, combo assembly, and 4-seat multiplayer pods, but cannot activate them until Codex promotes `SequencedSimulator` / `table.py` endpoints cleanly.
3. **Interactive Multi-Card / Filtered Subgraph Queries:** `SynergyExplorer` currently operates strictly over the single `links` slice (`limit=120`) embedded in `DeckAnalyzeResponse`; if a high-synergy deck exceeds 120 edges, non-commander 2-hop chains can be incomplete.
4. **Optional Shareable Analysis Links / Workspace Export:** Snapshots export/import cleanly as JSON files locally, while URL-shareable read-only report permalinks (gated behind an explicit user save action, not forced accounts) remain a future enhancement.
5. **Automated Browser Component / E2E Regression Suite:** Unit coverage exists for pure TS libraries (`frontend/tests/helpers.test.ts`), whereas DOM/React component interaction tests (React Testing Library / Playwright CI) are not yet wired into GitHub Actions.

---

## 3. Missing Backend Capabilities

Grounded directly in [`engine/benchmarks/V2.md`](../engine/benchmarks/V2.md), [`engine/benchmarks/INTELLIGENCE.md`](../engine/benchmarks/INTELLIGENCE.md), [`engine/app/card_intel/signals.py`](../engine/app/card_intel/signals.py), and [`engine/app/api/analyze.py`](../engine/app/api/analyze.py):

1. **Empirical Validation & Calibration Against Recorded Commander Games:** Current scoring uses the static `Effective Speed` formula (`simulation_metrics=None`) because `V2.md` explicitly warns live timing calibration awaits held-out real game records and independent human archetype labels (`INTELLIGENCE.md`).
2. **Sequenced Color, Draw, Tutor & Combo Simulation in Live API:** `GoldfishSimulator` v1 ignores colored pip sequencing, MDFC land back faces, draw spells, tutors, rituals, and Spellbook combo assembly (`avg_combo_assembly_turn = null`, `color_hit_rate_t3 = null`). Experimental `SequencedSimulator` exists offline but is not exposed in `analyze.py`.
3. **Card Intelligence Recall, Timing & Back-Face Coverage:** `signals.py` inspects front-face rules with regex/type heuristics and lacks back-face evaluation (`card_faces[1]`), interaction-timing semantics (instant vs sorcery speed, tap/mana activation gating), and commander substitution edge-case handling (`24` lower-support comparisons noted in `INTELLIGENCE.md`).
4. **Offline / Catalog Tag Parity & Subtype Edge Cases:** As `V2.md` notes, offline catalogs without Scryfall Tagger enrichment hit lower payoff recognition (`23/133` precons), and `validator.py` still has open checks for Spacecraft/Vehicle commanders before em dashes (`PROGRESS.md`).
5. **Explicit Provenance & Error Status Fields on `/analyze`:** `combos_status`, `engine_version`, `formula_version`, and `EventCurve` summaries are either omitted or overloaded onto warning strings.

---

## 4. Required Future API Extensions

All proposed backend endpoint and schema additions are specified with backward-compatible Pydantic contracts in [`docs/BACKEND_CAPABILITY_REQUESTS.md`](./BACKEND_CAPABILITY_REQUESTS.md):
- **R1 (P0):** Export `EventCurve` fixed-horizon cutoffs, `waiting_turns`, `median_turn`, and 95% Wilson CIs on `AnalyzeSimulationPayload`.
- **R2 (P0):** Add explicit `combos_status` enum plus `engine_version` & `formula_version` directly on `DeckAnalyzeResponse`.
- **R3 (P1):** Add `POST /api/v1/intelligence/links` for card-scoped / untruncated graph exploration plus per-strategy link counts and multi-card chain metadata.
- **R4 (P1):** Enrich `DeckIntelligence` card profiles with V3+ mechanical attributes plugging into `CardInspectorDrawer`'s `futureV3Metadata` slot.
- **R5 (P2):** Add opt-in `SequencedSimulator` stress-test (`remove`, `wipes`, `no_commander`) and 4-seat multiplayer diagnostic endpoints strictly separated from Power Rating.

---

## 5. Technical Debt

1. **Synchronous `/analyze` Critical Path:** `POST /api/v1/analyze` currently executes DB/sample resolution, synchronous external Commander Spellbook HTTP requests (up to timeout latency), lens evaluation, static scoring, Card Intelligence, and 1,000 NumPy Monte Carlo trials serially inside one request handler (`engine/app/api/analyze.py`).
2. **PostgreSQL Integration Tests Skipped Locally & CI Test Coverage Gaps:** 3 PostgreSQL integration tests skip locally when `DATABASE_URL` is absent; `.github/workflows/ci.yml` already provisions a `postgres:16-alpine` service container and runs `pytest -v`, while CI gaps remaining are `python -m benchmarks.calibrate --check` on the engine job and `npm run test` on the frontend job.
3. **Starlette `httpx2` Deprecation Warning:** Running `pytest` emits Starlette's `httpx` deprecation warning in `TestClient`; upgrading/pinning when Starlette/FastAPI versions align will silence CI noise.
4. **In-Repo Offline Catalog Size vs Richness:** `engine/app/api/samples.py` maintains a 248-card offline catalog for the 3 demo decks; keeping its fields synced with new `oracle_tags` or DFC updates requires discipline.
5. **Browser `localStorage` Ceiling (`~5 MB`):** `historyStorage.ts` caps snapshots at 50 entries and handles `QuotaExceededError` gracefully, because storing full `DeckAnalyzeResponse` JSON per snapshot (~80–120 KB each) can eventually hit browser quota if many decks are saved. Long-term deduplication (storing compact decklist + summary metrics or compressed IndexedDB blobs) will scale much further.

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

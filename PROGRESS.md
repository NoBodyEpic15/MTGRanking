# MTGRanking — Project Plan & Live Progress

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

### [~] Step 2 — Importers & Combos (`feat/step-2-importers-combos` — IN PROGRESS by Antigravity)
- Text decklist parser, Archidekt URL importer, Moxfield URL importer (with 403 paste fallback).
- Commander legality validator (partners, color identity, singleton exceptions).
- Cached Commander Spellbook client + FastAPI endpoints (`/api/v1/import`, `/api/v1/combos`).

### [ ] Step 3 — Commander Lenses, Monte Carlo Simulator & Scoring Engine (NEXT)
- `BaseSimulator` + NumPy `GoldfishSimulator` (opening hands, free mulligan, effective curve via `eCMC`, mana/turn, commander cast turn, lens payoff turns).
- Commander Lenses (`POLYMORPH_CHEAT_LENS`, `GRAVEYARD_ENGINE_LENS`, `COST_REDUCTION_LENS`, `COMMAND_ZONE_VALUE_LENS`, `STAX_CONTROL_LENS`) + `commander_overrides.json`.
- Official Dec 2026 WotC Brackets (`config/wotc_brackets.json`) + 6-pillar breakdown (Card Quality, Synergy/Anti-Synergy, Wincons/Combos, Effective Speed, Interaction/Resilience, Mana Base/Consistency).
- Benchmark calibration suite in `engine/benchmarks/`.

### [ ] Step 4 — Vertical Slice Frontend Dashboard (React + Tailwind)
- Unified import bar (Archidekt/Moxfield/paste) + sample decks.
- Top banner (Power `0–10`, Deckbuilding `%`, Official vs. Effective Bracket, Mismatch alert).
- Active Commander Lens card, 6-axis radar chart, Mana vs. Effective Curve chart, Combo Inspector, Scryfall card grid, Transparent Math drawer.

### [ ] Step 5 — Cloud Deployment & Automation
- Supabase PostgreSQL connection + GitHub Secrets (`DATABASE_URL`).
- Vercel frontend deployment + backend container deployment.

---

## Open Issues & Safe Parallel Tasks (No Conflicts with Step 2)
Pick any of these on a new branch while Step 2 is running:
1. **`fix/sync-workflow` (Quick Win):** Fix `.github/workflows/sync-scryfall.yml` line 18 (`Unrecognized named-value: 'secrets'` in job-level `if:`). Move `DATABASE_URL` into step `env:` and skip gracefully if empty.
2. **`feat/benchmark-decks`:** Create `engine/benchmarks/` with 15–25 real reference Commander decks (Precons ~3.5, casual Bracket 2–3, a *Jace, Multiverse Architect* Polymorph deck, Bracket 4, and cEDH ~9.5–10.0) with expected score ranges + JSON schema for automated calibration.
3. **`feat/simulator-design`:** Implement the decoupled `BaseSimulator` abstract interface and standalone NumPy `GoldfishSimulator` prototype + unit tests inside `engine/app/simulator/` (touching zero files in `importers/` or `combos/`).

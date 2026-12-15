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

### [x] Step 2 — Importers & Combos (`feat/step-2-importers-combos` — DONE)
- Plain-text decklist parser (`engine/app/importers/text_parser.py`) supporting Moxfield, Archidekt, and MTGO formats + PostgreSQL/trigram card catalog resolution (`resolver.py`).
- Archidekt URL importer (`archidekt.py`) and Moxfield URL importer (`moxfield.py`, with `MOXFIELD_USER_AGENT` and structured HTTP 502 plain-text fallback on Cloudflare/403).
- Commander legality validator (`validator.py`) covering 100-card total, partner/background/Doctor's Companion pairings, banlist, color identity, and singleton exceptions (*Relentless Rats*, *Seven Dwarves*, *Nazgûl*, Basic Lands).
- Cached Commander Spellbook client (`engine/app/combos/spellbook.py`) backed by PostgreSQL `combo_cache` + FastAPI routes (`POST /api/v1/import`, `POST /api/v1/combos`) and synchronized TypeScript contracts (`frontend/src/types/api.ts`).
- Fixed `.github/workflows/sync-scryfall.yml` to guard empty `DATABASE_URL` in bash instead of job-level `if:`.
- Verified with `ruff check`, `pytest` (25 passing with PostgreSQL 16; 22 passing / 3 DB-skipped offline), and frontend `typecheck`/`build`.

### [ ] Step 3 — Commander Lenses, Monte Carlo Simulator & Scoring Engine (NEXT — 2 Parallel Tracks)
- **Track A (`feat/step-3-lenses-brackets`):**
  - Commander Lenses (`POLYMORPH_CHEAT_LENS`, `GRAVEYARD_ENGINE_LENS`, `COST_REDUCTION_LENS`, `COMMAND_ZONE_VALUE_LENS`, `STAX_CONTROL_LENS`) + `commander_overrides.json`.
  - Official Dec 2026 WotC Brackets (`config/wotc_brackets.json`) + 6-pillar breakdown (Card Quality, Synergy/Anti-Synergy, Wincons/Combos, Effective Speed, Interaction/Resilience, Mana Base/Consistency), Power Rating (`0–10`), Deckbuilding Score (`0–100%`), and Improvement Advisor.
- **Track B (`feat/step-3-simulator-benchmarks`):**
  - Decoupled `BaseSimulator` + NumPy `GoldfishSimulator` (opening hands, free mulligan, effective curve via `eCMC`, mana/turn, commander cast turn, lens payoff turns).
  - Benchmark calibration suite and golden test decklists in `engine/benchmarks/`.

### [ ] Step 4 — Vertical Slice Frontend Dashboard (React + Tailwind)
- Unified import bar (Archidekt/Moxfield/paste) + sample decks.
- Top banner (Power `0–10`, Deckbuilding `%`, Official vs. Effective Bracket, Mismatch alert).
- Active Commander Lens card, 6-axis radar chart, Mana vs. Effective Curve chart, Combo Inspector, Scryfall card grid, Transparent Math drawer.

### [ ] Step 5 — Cloud Deployment & Automation
- Supabase PostgreSQL connection + GitHub Secrets (`DATABASE_URL`).
- Vercel frontend deployment + backend container deployment.

---

## Open Issues & Safe Parallel Tasks
Pick either parallel Step 3 track on a dedicated branch after Step 2 merges:
1. **`feat/step-3-lenses-brackets`:** Implement the Commander Lens system (`engine/app/lenses/`), Dec 2026 WotC Brackets (`config/wotc_brackets.json`), and the 6-pillar Power + Deckbuilding Score analyzer (`engine/app/analyzer/`).
2. **`feat/step-3-simulator-benchmarks`:** Implement the decoupled `BaseSimulator` abstract interface and NumPy `GoldfishSimulator` inside `engine/app/simulator/` plus 15–25 golden benchmark Commander decklists and calibration CLI in `engine/benchmarks/` (touching zero files in `lenses/`, `analyzer/`, or `api/`).

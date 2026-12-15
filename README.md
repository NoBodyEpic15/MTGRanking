# MTGRanking

Context-aware Magic: The Gathering Commander (EDH) deck analyzer answering three core questions without per-deck LLM calls:

1. **How strong is my deck?** — Absolute Power (`0.0 – 10.0`) + Official vs. Effective WotC Bracket (`1–5`).
2. **How well is my deck built?** — Deckbuilding Score (`0% – 100%`) tailored to your specific commander's mechanics via Commander Lenses.
3. **How can my deck improve?** — Actionable structural insights, anti-synergy detection, mana-base checks, and bracket-compliance cuts.

## Monorepo Layout

```text
MTGRanking/
├── frontend/               # React + TypeScript + Tailwind UI
├── engine/                 # Python FastAPI backend & core evaluation engine
│   ├── app/
│   │   ├── api/            # FastAPI routes (/analyze, /import, /cards, /health)
│   │   ├── importers/      # Decklist text, Archidekt API, Moxfield client
│   │   ├── card_intel/     # Scryfall parser, oracle_tags mapper, mechanic extractor
│   │   ├── lenses/         # Commander Lens system + commander_overrides.json
│   │   ├── simulator/      # Pluggable simulator architecture (BaseSimulator + GoldfishSimulator)
│   │   ├── analyzer/       # WotC Brackets (Dec 2026), 6-axis scoring, Power & Build Score
│   │   └── combos/         # Commander Spellbook API client + caching
│   ├── benchmarks/         # Golden test decklists + calibration runner CLI
│   └── tests/              # Pytest unit & integration tests
├── database/               # PostgreSQL schema migrations & Scryfall sync script
└── .github/workflows/      # CI tests + weekly Scryfall PostgreSQL sync
```

## Local Setup

### 1. Environment Configuration

```bash
cp .env.example .env
```

Point `DATABASE_URL` to your Supabase instance or start a local PostgreSQL 16 database with Docker:

```bash
docker compose up -d db
```

### 2. Python Engine & Database Migrations

```bash
python3 -m venv engine/.venv
engine/.venv/bin/pip install -e "./engine[dev]" -r database/requirements.txt

# Apply SQL migrations to PostgreSQL
engine/.venv/bin/python database/migrate.py
```

### 3. Sync Scryfall Card Catalog & Oracle Tags

Stream `oracle_cards` and `oracle_tags` directly from Scryfall into PostgreSQL without storing bulk JSON dumps in Git:

```bash
engine/.venv/bin/python database/sync_scryfall.py
```

For offline development or quick smoke tests:

```bash
# Seed from a local .jsonl.gz or .json file
engine/.venv/bin/python database/sync_scryfall.py --local-file path/to/oracle-cards.jsonl.gz

# Dry-run the first 50 cards from Scryfall without touching the database
engine/.venv/bin/python database/sync_scryfall.py --limit 50 --dry-run
```

### 4. Run Backend API & Frontend Dashboard

```bash
# Terminal 1: FastAPI engine
cd engine
.venv/bin/uvicorn app.main:app --reload --port 8000

# Terminal 2: React + Vite frontend
cd frontend
npm install
npm run dev
```

### 5. Run Tests & Linting

```bash
engine/.venv/bin/ruff check engine database
cd engine && .venv/bin/pytest -v
cd frontend && npm run typecheck && npm run build
```

## Cloud Deployment

Production configuration is ready for **Supabase** (PostgreSQL + Supavisor pooler), **Render / Docker** ([`engine/Dockerfile`](engine/Dockerfile), [`render.yaml`](render.yaml)), and **Vercel** ([`frontend/vercel.json`](frontend/vercel.json)).

- Test the containerized API + PostgreSQL stack locally:
  ```bash
  docker compose --profile full up --build
  ```
- Follow the step-by-step cloud setup instructions in [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

## Architecture & Roadmap

- [`docs/ARCHITECTURE_ROADMAP.md`](docs/ARCHITECTURE_ROADMAP.md) — Current platform audit against our 9-part vision, technical debt, bottlenecks, and proposed API improvements.
- [`docs/BACKEND_CAPABILITY_REQUESTS.md`](docs/BACKEND_CAPABILITY_REQUESTS.md) — Prioritized backend/API contract requests for Codex (`EventCurve` Wilson CIs, `combos_status`, card-scoped link queries, V3+ card attributes, and opt-in stress simulations).
- [`engine/benchmarks/INTELLIGENCE.md`](engine/benchmarks/INTELLIGENCE.md) & [`engine/benchmarks/V2.md`](engine/benchmarks/V2.md) — Reproducible benchmarks, strategy specificity audits, and experimental `SequencedSimulator` / 4-seat validation notes.


# AGENTS.md — Shared Rules for MTGRanking (Codex & Antigravity)

## Repository Architecture
- `frontend/`: React + TypeScript + Tailwind CSS (Vite). Connects to FastAPI backend.
- `engine/`: Python 3.11+ FastAPI backend, Card Intelligence, Commander Lenses, NumPy Goldfish Simulator, Analyzer.
- `database/`: PostgreSQL (Supabase-compatible) schema migrations and `sync_scryfall.py`.

## Hard Collaboration Rules
1. **Never work directly on `main`.** Always create a focused feature branch (`feat/...`, `fix/...`, `chore/...`) and keep changes scoped to the assigned folder/task.
2. **Do not break API contracts.** If modifying request/response fields in `engine/app/api/`, update Pydantic schemas and corresponding TypeScript types in `frontend/` in the same PR (or document clearly in the PR description).
3. **Keep `BaseSimulator` decoupled.** Never import FastAPI or DB models inside `engine/app/simulator/`.
4. **Database changes require migrations.** Add numbered SQL files in `database/migrations/`; never assume manual DB edits.
5. **No secrets or bulk data in Git.** Never commit `.env` files, API keys, card images, or Scryfall `.json`/`.gz` dumps.
6. **Always read `PROGRESS.md` first** to understand completed steps, active branches, and architectural decisions before writing code.
7. **Update `PROGRESS.md`** in your PR whenever you finish a milestone, fix an open issue, or add a major module.

## Required Verification Before Finishing Any Task
- **Backend (`engine/`):** Run `ruff check .` and `pytest` — all tests must pass.
- **Frontend (`frontend/`):** Run `npm run typecheck` (or `tsc --noEmit`) and `npm run build` — must succeed with zero errors.

# MTGRanking Cloud Deployment Guide

Deploy MTGRanking across **Supabase** (PostgreSQL + `pg_trgm`), **Render** (or any Docker host for the FastAPI engine), and **Vercel** (React + Vite frontend).

## Quickstart Checklist (10–15 Minutes to Go Live, Free Tier)

1. **Supabase Free (`DATABASE_URL`):** Create a project and copy both connection strings (Direct `:5432` for migrations/sync, Transaction Pooler `:6543` for Render).
2. **GitHub Actions (`Weekly Scryfall Sync`):** Add `DATABASE_URL` (Direct `:5432`) in **Repo Settings → Secrets and variables → Actions** and run **Weekly Scryfall Sync** once (`limit: 200` test, then blank for full Scryfall catalog).
3. **Render Free (`render.yaml`):** **New → Blueprint** on `NoBodyEpic15/MTGRanking` (`plan: free`). Set `DATABASE_URL` (Pooler `:6543`) and temporarily set `FRONTEND_ORIGIN=http://localhost:5173`.
4. **Vercel Free (`frontend/vercel.json`):** Import `NoBodyEpic15/MTGRanking`, set **Root Directory** = `frontend`, and add `VITE_API_BASE_URL=https://<your-render-service>.onrender.com` (no trailing slash).
5. **Wire CORS Back in Render:** Copy your `https://<your-app>.vercel.app` domain (no trailing slash) into both `FRONTEND_ORIGIN` and `CORS_ORIGINS` on Render and save.
6. **Cold Starts & Sample Mode:** Render's free tier sleeps after ~15 minutes of inactivity (15–45s wake-up; the frontend header and `Waking server...` banner retry automatically). If `DATABASE_URL` is omitted or empty, `/health` reports `database: "unconfigured"` and the frontend enters **Sample-only** mode so built-in sample decks still work immediately.

---

## 1. Supabase PostgreSQL & Weekly Scryfall Sync

1. Create a new Supabase project and open **Project Settings → Database → Connection string**.
2. Notice the two Supabase connection modes:
   - **Direct connection (port `5432`, e.g. `db.<ref>.supabase.co:5432`)** — Recommended for `database/migrate.py` and the weekly GitHub Action (`sync-scryfall.yml`) bulk upsert.
   - **Transaction Pooler / Supavisor (port `6543`, `*.pooler.supabase.com:6543`)** — Ideal for the stateless FastAPI web runtime.
   - Both `engine/app/db.py` and `database/db_utils.py` automatically normalize `postgres://` URLs, enforce `sslmode=require` on `*.supabase.co` / `*.supabase.com` hosts when `sslmode` is omitted, and set `prepare_threshold=None` on Supavisor pooler URLs for `psycopg` v3 compatibility.

3. Apply migrations locally once (using the direct connection URL):
   ```bash
   export DATABASE_URL="postgresql://postgres:<PASSWORD>@db.<PROJECT_REF>.supabase.co:5432/postgres"
   python database/migrate.py
   ```
   *(The migration `001_initial_schema.sql` enables `pg_trgm` automatically.)*

4. Configure automated weekly Scryfall ingestion:
   - Open your GitHub repository → **Settings → Secrets and variables → Actions**.
   - Add repository secret **`DATABASE_URL`** with your Supabase **direct** connection URL.
   - Open **Actions → Weekly Scryfall Sync → Run workflow** and run a smoke test with `limit: 200` first, then run again with an empty `limit` to load the full canonical Scryfall catalog and `oracle_tags`.

---

## 2. Backend FastAPI Engine (`render.yaml` / Docker)

The backend ships with [`engine/Dockerfile`](../engine/Dockerfile) (built from the repository root context) and a Render Blueprint in [`render.yaml`](../render.yaml).

### Option A: Render Blueprint (Recommended)
1. In Render, click **New → Blueprint** and connect the `NoBodyEpic15/MTGRanking` repository.
2. Render detects [`render.yaml`](../render.yaml) (`mtgranking-api`, Docker runtime, health check `/health`).
3. Set the required secret environment variables in Render:
   - `DATABASE_URL`: Your Supabase **Transaction Pooler** (`port 6543`) or Direct URI.
   - `FRONTEND_ORIGIN`: Your deployed Vercel URL (for example `https://mtgranking.vercel.app`).
   - `CORS_ORIGINS`: Comma-separated list of allowed frontend origins (can mirror `FRONTEND_ORIGIN`).
4. Note your deployed backend URL (e.g., `https://mtgranking-api.onrender.com`) and verify `GET /health` returns `{"status": "ok", "database": "connected", ...}`.

### Option B: Fly.io / Railway / Cloud Run / Local Container Verification
Any container platform can build and run the same image from the repository root:
```bash
docker build -f engine/Dockerfile -t mtgranking-api .
docker run --rm -p 8000:8000 \
  -e DATABASE_URL="postgresql://..." \
  -e FRONTEND_ORIGIN="https://mtgranking.vercel.app" \
  mtgranking-api
```
Or run PostgreSQL 16 + the containerized FastAPI backend together locally with Docker Compose:
```bash
docker compose --profile full up --build
```

---

## 3. Frontend Dashboard (Vercel)

[`frontend/vercel.json`](../frontend/vercel.json) configures Vite output, SPA fallback rewrites, asset caching, and security headers.

1. In Vercel, click **Add New → Project** and select `NoBodyEpic15/MTGRanking`.
2. Set **Root Directory** to `frontend`.
3. Add environment variable:
   - `VITE_API_BASE_URL` = `https://<your-backend-url>` (no trailing slash).
4. Deploy.
5. Copy the resulting Vercel production domain (`https://<your-app>.vercel.app`) back into your backend's `FRONTEND_ORIGIN` (and `CORS_ORIGINS`) environment variable so browser requests pass CORS.

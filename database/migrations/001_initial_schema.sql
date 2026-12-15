-- MTGRanking Initial PostgreSQL Schema (Supabase-compatible)

CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE TABLE IF NOT EXISTS schema_migrations (
    version TEXT PRIMARY KEY,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS cards (
    oracle_id UUID PRIMARY KEY,
    name TEXT NOT NULL,
    name_normalized TEXT NOT NULL,
    front_face_name TEXT,
    layout TEXT NOT NULL DEFAULT 'normal',
    mana_cost TEXT,
    cmc DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    type_line TEXT NOT NULL DEFAULT '',
    oracle_text TEXT NOT NULL DEFAULT '',
    colors TEXT[] NOT NULL DEFAULT '{}',
    color_identity TEXT[] NOT NULL DEFAULT '{}',
    keywords TEXT[] NOT NULL DEFAULT '{}',
    legalities JSONB NOT NULL DEFAULT '{}'::jsonb,
    edhrec_rank INTEGER,
    prices JSONB NOT NULL DEFAULT '{}'::jsonb,
    image_uris JSONB NOT NULL DEFAULT '{}'::jsonb,
    card_faces JSONB NOT NULL DEFAULT '[]'::jsonb,
    oracle_tags TEXT[] NOT NULL DEFAULT '{}',
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_cards_name_lower
    ON cards (LOWER(name));

CREATE INDEX IF NOT EXISTS idx_cards_name_normalized
    ON cards (name_normalized);

CREATE INDEX IF NOT EXISTS idx_cards_front_face_lower
    ON cards (LOWER(front_face_name))
    WHERE front_face_name IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_cards_name_trgm
    ON cards USING GIN (name gin_trgm_ops);

CREATE INDEX IF NOT EXISTS idx_cards_oracle_tags_gin
    ON cards USING GIN (oracle_tags);

CREATE INDEX IF NOT EXISTS idx_cards_color_identity_gin
    ON cards USING GIN (color_identity);

CREATE INDEX IF NOT EXISTS idx_cards_edhrec_rank
    ON cards (edhrec_rank)
    WHERE edhrec_rank IS NOT NULL;

CREATE TABLE IF NOT EXISTS oracle_tag_definitions (
    tag_id UUID PRIMARY KEY,
    slug TEXT NOT NULL UNIQUE,
    label TEXT NOT NULL,
    description TEXT,
    parent_ids UUID[] NOT NULL DEFAULT '{}',
    child_ids UUID[] NOT NULL DEFAULT '{}',
    aliases TEXT[] NOT NULL DEFAULT '{}',
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS sync_metadata (
    source_type TEXT PRIMARY KEY,
    bulk_id UUID,
    remote_updated_at TIMESTAMPTZ,
    last_synced_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    records_processed INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'success',
    notes TEXT
);

CREATE TABLE IF NOT EXISTS combo_cache (
    deck_hash TEXT PRIMARY KEY,
    card_count INTEGER NOT NULL,
    commander_names TEXT[] NOT NULL DEFAULT '{}',
    response_payload JSONB NOT NULL,
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_combo_cache_expires_at
    ON combo_cache (expires_at);

CREATE TABLE IF NOT EXISTS deck_evaluations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_type TEXT NOT NULL,
    source_url TEXT,
    deck_name TEXT,
    commanders TEXT[] NOT NULL DEFAULT '{}',
    deck_hash TEXT NOT NULL,
    decklist_raw TEXT NOT NULL,
    active_lenses TEXT[] NOT NULL DEFAULT '{}',
    power_rating DOUBLE PRECISION NOT NULL,
    deckbuilding_score DOUBLE PRECISION NOT NULL,
    official_bracket SMALLINT NOT NULL CHECK (official_bracket BETWEEN 1 AND 5),
    effective_bracket SMALLINT NOT NULL CHECK (effective_bracket BETWEEN 1 AND 5),
    evaluation_payload JSONB NOT NULL,
    engine_version TEXT NOT NULL DEFAULT '0.1.0',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_deck_evaluations_deck_hash
    ON deck_evaluations (deck_hash);

CREATE INDEX IF NOT EXISTS idx_deck_evaluations_created_at
    ON deck_evaluations (created_at DESC);

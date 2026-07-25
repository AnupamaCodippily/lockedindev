-- Runs once on first container start (empty data volume).
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS goals (
    id          SERIAL PRIMARY KEY,
    domain      TEXT NOT NULL,
    detail      TEXT DEFAULT '',
    priority    INTEGER DEFAULT 3,
    created_at  TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS events (
    id          SERIAL PRIMARY KEY,
    title       TEXT NOT NULL,
    description TEXT DEFAULT '',
    starts_at   TIMESTAMPTZ NOT NULL,
    ends_at     TIMESTAMPTZ,
    kind        TEXT DEFAULT 'reminder',
    created_by  TEXT DEFAULT 'user',
    created_at  TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS interests (
    id          SERIAL PRIMARY KEY,
    name        TEXT NOT NULL,
    kind        TEXT DEFAULT 'technology',
    source      TEXT DEFAULT 'chat',
    note        TEXT DEFAULT '',
    created_at  TIMESTAMPTZ DEFAULT now(),
    updated_at  TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS lessons (
    id          SERIAL PRIMARY KEY,
    category    TEXT DEFAULT 'insight',
    content     TEXT NOT NULL,
    tech        TEXT DEFAULT '',
    created_at  TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS feed_items (
    id             SERIAL PRIMARY KEY,
    technology     TEXT NOT NULL,
    title          TEXT NOT NULL,
    url            TEXT NOT NULL,
    source         TEXT DEFAULT '',
    preview        TEXT DEFAULT '',
    published_hint TEXT DEFAULT '',
    reaction       TEXT,
    shared_to      TEXT,
    created_at     TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS inbox (
    id          SERIAL PRIMARY KEY,
    agent       TEXT NOT NULL,
    content     TEXT NOT NULL,
    read        BOOLEAN DEFAULT false,
    created_at  TIMESTAMPTZ DEFAULT now()
);

-- Knowledge base chunks for RAG. Dimension 384 matches BAAI/bge-small-en-v1.5.
CREATE TABLE IF NOT EXISTS documents (
    id          SERIAL PRIMARY KEY,
    source      TEXT NOT NULL,
    title       TEXT DEFAULT '',
    domain      TEXT DEFAULT '',
    created_at  TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS chunks (
    id           SERIAL PRIMARY KEY,
    document_id  INTEGER REFERENCES documents(id) ON DELETE CASCADE,
    content      TEXT NOT NULL,
    embedding    vector(384),
    created_at   TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS chunks_embedding_idx
    ON chunks USING hnsw (embedding vector_cosine_ops);

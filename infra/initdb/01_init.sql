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

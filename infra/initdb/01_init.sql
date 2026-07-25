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

CREATE TABLE IF NOT EXISTS flashcards (
    id            SERIAL PRIMARY KEY,
    front         TEXT NOT NULL,
    back          TEXT NOT NULL,
    tech          TEXT DEFAULT '',
    source        TEXT DEFAULT 'manual',
    ease          REAL DEFAULT 2.5,
    interval      INTEGER DEFAULT 0,
    reps          INTEGER DEFAULT 0,
    lapses        INTEGER DEFAULT 0,
    due_at        TIMESTAMPTZ DEFAULT now(),
    last_reviewed TIMESTAMPTZ,
    created_at    TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS card_reviews (
    id           SERIAL PRIMARY KEY,
    card_id      INTEGER,
    rating       TEXT NOT NULL,
    correct      BOOLEAN DEFAULT false,
    tech         TEXT DEFAULT '',
    reviewed_at  TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS quizzes (
    id          SERIAL PRIMARY KEY,
    title       TEXT NOT NULL,
    source      TEXT DEFAULT 'manual',
    created_at  TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS quiz_questions (
    id           SERIAL PRIMARY KEY,
    quiz_id      INTEGER,
    question     TEXT NOT NULL,
    options      TEXT DEFAULT '[]',
    answer_index INTEGER DEFAULT 0,
    explanation  TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS quiz_attempts (
    id          SERIAL PRIMARY KEY,
    quiz_id     INTEGER,
    score       INTEGER DEFAULT 0,
    total       INTEGER DEFAULT 0,
    answers     TEXT DEFAULT '[]',
    created_at  TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS jobs (
    id          SERIAL PRIMARY KEY,
    kind        TEXT NOT NULL,
    label       TEXT DEFAULT '',
    status      TEXT DEFAULT 'pending',
    payload     TEXT DEFAULT '{}',
    result      TEXT DEFAULT '',
    error       TEXT DEFAULT '',
    created_at  TIMESTAMPTZ DEFAULT now(),
    updated_at  TIMESTAMPTZ DEFAULT now()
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

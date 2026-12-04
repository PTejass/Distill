-- 001_initial_schema.sql
-- Run this in Supabase -> SQL Editor

CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY,
    email VARCHAR(320) NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS submissions (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    content_hash VARCHAR(64) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_submissions_user_created
    ON submissions (user_id, created_at DESC);

CREATE INDEX IF NOT EXISTS ix_submissions_content_hash
    ON submissions (content_hash);

CREATE TABLE IF NOT EXISTS submission_items (
    id UUID PRIMARY KEY,
    submission_id UUID NOT NULL REFERENCES submissions(id) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    content TEXT NOT NULL,
    word_count INTEGER NOT NULL,
    CONSTRAINT uq_submission_items_sub_pos UNIQUE (submission_id, position),
    CONSTRAINT ck_submission_items_position CHECK (position BETWEEN 1 AND 10),
    CONSTRAINT ck_submission_items_word_count CHECK (word_count BETWEEN 150 AND 250)
);

CREATE TABLE IF NOT EXISTS analyses (
    id UUID PRIMARY KEY,
    submission_id UUID NOT NULL UNIQUE REFERENCES submissions(id) ON DELETE CASCADE,
    analysis_text TEXT NOT NULL,
    word_count INTEGER NOT NULL,
    model_used VARCHAR(100) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_analyses_word_count CHECK (word_count <= 100)
);

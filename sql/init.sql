-- PostgreSQL schema for Task API (idempotent: safe to run on every startup)
CREATE TABLE IF NOT EXISTS tasks (
    id    SERIAL  PRIMARY KEY,
    title TEXT    NOT NULL,
    done  BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX IF NOT EXISTS idx_tasks_done ON tasks (done);
CREATE INDEX IF NOT EXISTS idx_tasks_title ON tasks (LOWER(title));

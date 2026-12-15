"""Measure PostgreSQL EXPLAIN ANALYZE before and after indexing `done` on 50,000 rows.

Uses an isolated temporary table `tasks_bench` (dropped automatically at the end)
so the real `tasks` table is never modified.

Usage:  .venv/bin/python scripts/benchmark_index.py [--output docs/explain-analyze.txt]
"""
import argparse
import os
from pathlib import Path

from dotenv import load_dotenv
import psycopg

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env", override=False)

parser = argparse.ArgumentParser()
parser.add_argument("--output", default="docs/explain-analyze.txt")
options = parser.parse_args()

QUERY = "EXPLAIN ANALYZE SELECT id, title, done FROM tasks_bench WHERE done = TRUE"
lines: list[str] = []


def log(text: str = "") -> None:
    print(text)
    lines.append(text)


with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as conn:
    conn.execute("DROP TABLE IF EXISTS tasks_bench")
    conn.execute(
        """
        CREATE TABLE tasks_bench (
            id    SERIAL  PRIMARY KEY,
            title TEXT    NOT NULL,
            done  BOOLEAN NOT NULL DEFAULT FALSE
        )
        """
    )
    # Seed 50,000 rows where 1% (500 rows) are completed so the index is selective.
    conn.execute(
        """
        INSERT INTO tasks_bench (title, done)
        SELECT 'Task #' || g, (g % 100 = 0)
        FROM generate_series(1, 50000) AS g
        """
    )
    conn.execute("ANALYZE tasks_bench")

    log("=== BEFORE INDEX (50,000 rows, 500 completed) ===")
    for (line,) in conn.execute(QUERY).fetchall():
        log(line)

    conn.execute("CREATE INDEX idx_tasks_bench_done ON tasks_bench (done)")
    conn.execute("ANALYZE tasks_bench")

    log()
    log("=== AFTER INDEX: CREATE INDEX idx_tasks_bench_done ON tasks_bench (done) ===")
    for (line,) in conn.execute(QUERY).fetchall():
        log(line)

    conn.execute("DROP TABLE tasks_bench")

(ROOT / options.output).write_text("\n".join(lines) + "\n", encoding="utf-8")

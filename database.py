"""PostgreSQL repository layer (Stage 1: connection via .env, schema init & seed).

Every line that talks to the database lives in this module so main.py routes
stay completely unchanged across storage swaps (memory -> SQLite -> Postgres).
"""
import os
from contextlib import contextmanager
from pathlib import Path
import sqlite3

from dotenv import load_dotenv
import psycopg
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parent
INIT_SQL_PATH = ROOT / "sql" / "init.sql"
DEFAULT_SQLITE_PATH = ROOT / "tasks.db"

SEED_TASKS = [
    ("Study Python", False),
    ("Build my first API", False),
    ("Read the assignment", True),
]

SEED_ADVISORY_LOCK_KEY = 424201

# Load local .env if present; existing OS environment variables always win.
load_dotenv(ROOT / ".env", override=False)


def database_url() -> str:
    """Return the PostgreSQL connection string from the environment."""
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError(
            "DATABASE_URL is not set. Copy .env.example to .env or pass DATABASE_URL in the environment."
        )
    return url


@contextmanager
def connect():
    """Open a PostgreSQL connection with dict rows and close it reliably."""
    with psycopg.connect(database_url(), row_factory=dict_row) as connection:
        yield connection


def init_db() -> None:
    """Create the tasks table and indexes from sql/init.sql, then seed once if empty."""
    schema_sql = INIT_SQL_PATH.read_text(encoding="utf-8")
    with connect() as connection:
        with connection.transaction():
            # Serialize concurrent startups so two containers never seed twice.
            connection.execute("SELECT pg_advisory_xact_lock(%s)", (SEED_ADVISORY_LOCK_KEY,))
            for statement in schema_sql.split(";"):
                stmt = statement.strip()
                if stmt:
                    connection.execute(stmt)
            row = connection.execute("SELECT COUNT(*) AS count FROM tasks").fetchone()
            if row["count"] == 0:
                with connection.cursor() as cursor:
                    cursor.executemany(
                        "INSERT INTO tasks (title, done) VALUES (%s, %s)",
                        SEED_TASKS,
                    )


# --- Legacy SQLite CRUD helpers (swapped to Postgres in Stages 2 and 3) ---

def _sqlite_connect():
    conn = sqlite3.connect(os.environ.get("TASKS_DB_PATH", DEFAULT_SQLITE_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def _to_task(row) -> dict:
    return {"id": row["id"], "title": row["title"], "done": bool(row["done"])}


def _escape_like(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def list_tasks(
    search: str | None = None,
    done: bool | None = None,
    sort: str = "id",
) -> list[dict]:
    conn = _sqlite_connect()
    try:
        rows = conn.execute("SELECT id, title, done FROM tasks ORDER BY id").fetchall()
        return [_to_task(row) for row in rows]
    finally:
        conn.close()


def get_stats() -> dict:
    conn = _sqlite_connect()
    try:
        row = conn.execute(
            "SELECT COUNT(*) AS total, COUNT(CASE WHEN done = 1 THEN 1 END) AS completed, "
            "COUNT(CASE WHEN done = 0 THEN 1 END) AS pending FROM tasks"
        ).fetchone()
        return dict(row)
    finally:
        conn.close()


def get_task(task_id: int) -> dict | None:
    conn = _sqlite_connect()
    try:
        row = conn.execute("SELECT id, title, done FROM tasks WHERE id = ?", (task_id,)).fetchone()
        return _to_task(row) if row else None
    finally:
        conn.close()


def create_task(title: str) -> dict:
    conn = _sqlite_connect()
    try:
        cur = conn.execute("INSERT INTO tasks (title, done) VALUES (?, ?)", (title, 0))
        conn.commit()
        return {"id": cur.lastrowid, "title": title, "done": False}
    finally:
        conn.close()


def update_task(task_id: int, changes: dict) -> dict | None:
    conn = _sqlite_connect()
    try:
        row = conn.execute("SELECT id, title, done FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if row is None:
            return None
        task = {**_to_task(row), **changes}
        conn.execute(
            "UPDATE tasks SET title = ?, done = ? WHERE id = ?",
            (task["title"], int(task["done"]), task_id),
        )
        conn.commit()
        return task
    finally:
        conn.close()


def delete_task(task_id: int) -> bool:
    conn = _sqlite_connect()
    try:
        cur = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        conn.commit()
        return cur.rowcount == 1
    finally:
        conn.close()

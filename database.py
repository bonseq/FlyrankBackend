"""PostgreSQL repository layer for Task API.

Every line that talks to PostgreSQL lives in this module so the HTTP routes in
main.py stay unchanged across storage swaps (memory -> SQLite -> PostgreSQL).
All user values are passed separately via psycopg's ``%s`` placeholders.
"""
import os
from contextlib import contextmanager
from pathlib import Path

from dotenv import load_dotenv
import psycopg
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parent
INIT_SQL_PATH = ROOT / "sql" / "init.sql"

SEED_TASKS = [
    ("Study Python", False),
    ("Build my first API", False),
    ("Read the assignment", True),
]

SEED_ADVISORY_LOCK_KEY = 424201

# Load local .env if present; existing OS environment variables always take precedence.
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
    """Open a PostgreSQL connection with dict rows and close it cleanly on exit."""
    with psycopg.connect(database_url(), row_factory=dict_row) as connection:
        yield connection


def init_db() -> None:
    """Create the tasks table and indexes from sql/init.sql, then seed once if empty."""
    schema_sql = INIT_SQL_PATH.read_text(encoding="utf-8")
    with connect() as connection:
        with connection.transaction():
            # Serialize concurrent startups so two containers never double-seed.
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


def _to_task(row: dict) -> dict:
    return {"id": row["id"], "title": row["title"], "done": bool(row["done"])}


def _escape_like(term: str) -> str:
    """Escape LIKE wildcards so literal '%' and '_' characters match themselves."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def list_tasks(
    search: str | None = None,
    done: bool | None = None,
    sort: str = "id",
) -> list[dict]:
    clauses: list[str] = []
    params: list[object] = []

    if search is not None and search.strip() != "":
        clauses.append("title ILIKE %s ESCAPE '\\'")
        params.append(f"%{_escape_like(search.strip())}%")
    if done is not None:
        clauses.append("done = %s")
        params.append(done)

    order_by = "LOWER(title), id" if sort == "title" else "id"
    sql = "SELECT id, title, done FROM tasks"
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += f" ORDER BY {order_by}"

    with connect() as connection:
        rows = connection.execute(sql, params).fetchall()
    return [_to_task(row) for row in rows]


def get_task(task_id: int) -> dict | None:
    with connect() as connection:
        row = connection.execute(
            "SELECT id, title, done FROM tasks WHERE id = %s", (task_id,)
        ).fetchone()
    return _to_task(row) if row else None


def create_task(title: str) -> dict:
    """Insert a new task; PostgreSQL assigns the id and RETURNING hands it back."""
    with connect() as connection:
        row = connection.execute(
            "INSERT INTO tasks (title, done) VALUES (%s, %s) RETURNING id, title, done",
            (title, False),
        ).fetchone()
        connection.commit()
    return _to_task(row)


def update_task(task_id: int, changes: dict) -> dict | None:
    """Apply a partial update atomically using SELECT ... FOR UPDATE."""
    with connect() as connection:
        with connection.transaction():
            row = connection.execute(
                "SELECT id, title, done FROM tasks WHERE id = %s FOR UPDATE",
                (task_id,),
            ).fetchone()
            if row is None:
                return None
            task = {**_to_task(row), **changes}
            updated = connection.execute(
                "UPDATE tasks SET title = %s, done = %s WHERE id = %s RETURNING id, title, done",
                (task["title"], task["done"], task_id),
            ).fetchone()
    return _to_task(updated)


def delete_task(task_id: int) -> bool:
    """Delete a task by id. Returns False when the id does not exist."""
    with connect() as connection:
        cursor = connection.execute("DELETE FROM tasks WHERE id = %s", (task_id,))
        connection.commit()
    return cursor.rowcount == 1


def ping_db() -> bool:
    """Verify PostgreSQL connectivity with SELECT 1 (used by health checks)."""
    with connect() as connection:
        row = connection.execute("SELECT 1 AS ok").fetchone()
    return row is not None and row["ok"] == 1


def ping_redis() -> str:
    """Ping Redis if REDIS_URL is configured; returns 'ok' or 'unconfigured'."""
    redis_url = os.environ.get("REDIS_URL")
    if not redis_url:
        return "unconfigured"
    import redis

    client = redis.Redis.from_url(redis_url, socket_connect_timeout=2, socket_timeout=2)
    try:
        return "ok" if client.ping() else "error"
    finally:
        client.close()


def get_stats() -> dict:
    """Compute task counts directly in PostgreSQL using COUNT(*)."""
    with connect() as connection:
        row = connection.execute(
            """
            SELECT
                COUNT(*) AS total,
                COUNT(*) FILTER (WHERE done) AS completed,
                COUNT(*) FILTER (WHERE NOT done) AS pending
            FROM tasks
            """
        ).fetchone()
    return {
        "total": row["total"],
        "completed": row["completed"],
        "pending": row["pending"],
    }

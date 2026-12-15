"""Storage layer: the only module that talks to SQLite.

The routes in main.py never build SQL. They call the functions below, which
always pass user input as parameters (the ``?`` placeholders), never glued
into the SQL text.
"""
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "tasks.db"

SEED_TASKS = [
    ("Study Python", False),
    ("Build my first API", False),
    ("Read the assignment", True),
]


def db_path() -> Path:
    """Database file location. TASKS_DB_PATH overrides it (tests use a temp file)."""
    return Path(os.environ.get("TASKS_DB_PATH", DEFAULT_DB_PATH))


@contextmanager
def connect():
    """Open the database file. SQLite creates the file if it does not exist yet.

    ``isolation_level=None`` keeps Python from opening hidden transactions:
    every single statement commits on its own, and multi-step changes use
    ``transaction()`` explicitly.
    """
    connection = sqlite3.connect(db_path(), isolation_level=None)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
    finally:
        connection.close()


@contextmanager
def transaction(connection):
    """All-or-nothing block: COMMIT if everything works, ROLLBACK on any error.

    BEGIN IMMEDIATE takes the write lock up front, so two processes cannot
    both read "the table is empty" and seed twice.
    """
    connection.execute("BEGIN IMMEDIATE")
    try:
        yield
    except BaseException:
        connection.execute("ROLLBACK")
        raise
    connection.execute("COMMIT")


def init_db() -> None:
    """Create the tasks table if missing and seed three tasks atomically when empty."""
    with connect() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id    INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT    NOT NULL,
                done  INTEGER NOT NULL DEFAULT 0 CHECK (done IN (0, 1))
            )
            """
        )
        # Indexes speed up filtering by status (WHERE done = ?) and alphabetical sorting.
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_tasks_done ON tasks (done)"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_tasks_title ON tasks (title COLLATE NOCASE)"
        )
        with transaction(connection):
            (count,) = connection.execute("SELECT COUNT(*) FROM tasks").fetchone()
            if count == 0:
                connection.executemany(
                    "INSERT INTO tasks (title, done) VALUES (?, ?)",
                    [(title, int(done)) for title, done in SEED_TASKS],
                )


def _to_task(row: sqlite3.Row) -> dict:
    """Turn a database row into the JSON shape of the API (done 0/1 -> false/true)."""
    return {"id": row["id"], "title": row["title"], "done": bool(row["done"])}


def _escape_like(term: str) -> str:
    """Escape SQL LIKE wildcards so literal '%' and '_' characters match themselves."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def list_tasks(
    search: str | None = None,
    done: bool | None = None,
    sort: str = "id",
) -> list[dict]:
    clauses: list[str] = []
    params: list[object] = []

    if search is not None and search.strip() != "":
        clauses.append("title LIKE ? ESCAPE '\\'")
        params.append(f"%{_escape_like(search.strip())}%")
    if done is not None:
        clauses.append("done = ?")
        params.append(int(done))

    order_by = "title COLLATE NOCASE, id" if sort == "title" else "id"
    sql = "SELECT id, title, done FROM tasks"
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += f" ORDER BY {order_by}"

    with connect() as connection:
        rows = connection.execute(sql, params).fetchall()
    return [_to_task(row) for row in rows]


def get_stats() -> dict:
    """Compute task counts directly in SQL instead of counting rows in Python."""
    with connect() as connection:
        row = connection.execute(
            """
            SELECT
                COUNT(*) AS total,
                COUNT(CASE WHEN done = 1 THEN 1 END) AS completed,
                COUNT(CASE WHEN done = 0 THEN 1 END) AS pending
            FROM tasks
            """
        ).fetchone()
    return {
        "total": row["total"],
        "completed": row["completed"],
        "pending": row["pending"],
    }


def get_task(task_id: int) -> dict | None:
    with connect() as connection:
        row = connection.execute(
            "SELECT id, title, done FROM tasks WHERE id = ?", (task_id,)
        ).fetchone()
    return _to_task(row) if row else None


def create_task(title: str) -> dict:
    """Insert a new task; SQLite chooses the id."""
    with connect() as connection:
        cursor = connection.execute(
            "INSERT INTO tasks (title, done) VALUES (?, ?)", (title, 0)
        )
    return {"id": cursor.lastrowid, "title": title, "done": False}


def update_task(task_id: int, changes: dict) -> dict | None:
    """Apply a partial update. Returns None when the id does not exist.

    Reading the current row and writing it back happen inside one transaction,
    so another request cannot change the task in between.
    """
    with connect() as connection, transaction(connection):
        row = connection.execute(
            "SELECT id, title, done FROM tasks WHERE id = ?", (task_id,)
        ).fetchone()
        if row is None:
            return None
        task = {**_to_task(row), **changes}
        connection.execute(
            "UPDATE tasks SET title = ?, done = ? WHERE id = ?",
            (task["title"], int(task["done"]), task_id),
        )
    return task


def delete_task(task_id: int) -> bool:
    """Delete a task. Returns False when the id does not exist."""
    with connect() as connection:
        cursor = connection.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    return cursor.rowcount == 1

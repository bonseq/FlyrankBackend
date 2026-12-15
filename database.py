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
    """Create the tasks table if missing and seed three tasks only when it is empty."""
    with connect() as connection, transaction(connection):
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id    INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT    NOT NULL,
                done  INTEGER NOT NULL DEFAULT 0 CHECK (done IN (0, 1))
            )
            """
        )
        (count,) = connection.execute("SELECT COUNT(*) FROM tasks").fetchone()
        if count == 0:
            connection.executemany(
                "INSERT INTO tasks (title, done) VALUES (?, ?)",
                [(title, int(done)) for title, done in SEED_TASKS],
            )

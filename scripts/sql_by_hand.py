"""Stage 4: talk to tasks.db directly while the API is running.

Runs the five assignment queries with Python's sqlite3 module (the same SQL
you would type into DB Browser's "Execute SQL" tab) against the exact file the
server uses, and calls GET /tasks after every change, with no restart.

Usage:  .venv/bin/python scripts/sql_by_hand.py [--output docs/sql-by-hand.txt]
"""
import argparse
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
BASE = "http://127.0.0.1:8001"
QUERIES = [
    ("SELECT * FROM tasks;", "list every task"),
    ("SELECT * FROM tasks WHERE done = 1;", "only completed tasks"),
    ("SELECT COUNT(*) FROM tasks;", "how many tasks are there?"),
    ("UPDATE tasks SET done = 1;", "mark every task completed"),
    ("DELETE FROM tasks WHERE done = 1;", "delete all completed tasks"),
]

parser = argparse.ArgumentParser()
parser.add_argument("--output", default="docs/sql-by-hand.txt")
options = parser.parse_args()
lines = []


def log(text=""):
    print(text)
    lines.append(text)


def api_tasks():
    with urlopen(BASE + "/tasks", timeout=2) as response:
        return json.load(response)


with tempfile.TemporaryDirectory() as folder:
    db_file = Path(folder) / "tasks.db"
    env = {**os.environ, "TASKS_DB_PATH": str(db_file)}
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "main:app", "--port", "8001"],
        cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(50):
            try:
                api_tasks()
                break
            except (URLError, ConnectionError):
                time.sleep(0.1)
        log("API running (one process for the whole session). Fresh tasks.db with the seed.")
        log(f"GET /tasks -> {json.dumps(api_tasks())}")
        connection = sqlite3.connect(db_file, isolation_level=None)  # autocommit, like DB Browser's "Write Changes"
        for sql, comment in QUERIES:
            log()
            log(f"sqlite> {sql:<38} -- {comment}")
            cursor = connection.execute(sql)
            if sql.startswith("SELECT"):
                for row in cursor.fetchall():
                    log(f"  {row}")
            else:
                log(f"  {cursor.rowcount} row(s) changed")
                log(f"  GET /tasks (same server, no restart) -> {json.dumps(api_tasks())}")
        connection.close()
    finally:
        server.terminate()
        server.wait(timeout=5)

(ROOT / options.output).write_text("\n".join(lines) + "\n", encoding="utf-8")

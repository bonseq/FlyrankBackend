"""Prove persistence with real server restarts.

Starts Uvicorn on port 8001 with a temporary database file, then creates,
updates and deletes a task, restarting the server between every step.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
BASE = "http://127.0.0.1:8001"


def request(method, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = Request(BASE + path, data=data, method=method,
                  headers={"Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=2) as response:
            payload = response.read()
            return response.status, json.loads(payload) if payload else None
    except HTTPError as error:
        return error.code, json.loads(error.read())


@contextmanager
def server(db_file):
    env = {**os.environ, "TASKS_DB_PATH": str(db_file)}
    process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "main:app", "--port", "8001"],
        cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(50):
            if process.poll() is not None:
                raise RuntimeError("The test server could not start")
            try:
                request("GET", "/health")
                break
            except (URLError, ConnectionError, TimeoutError):
                time.sleep(0.1)
        else:
            raise RuntimeError("The server did not respond")
        yield
    finally:
        process.terminate()
        process.wait(timeout=5)


with tempfile.TemporaryDirectory() as folder:
    db_file = Path(folder) / "tasks.db"
    assert not db_file.exists()

    with server(db_file):
        assert db_file.exists(), "tasks.db should be created automatically"
        status, tasks = request("GET", "/tasks")
        assert status == 200 and len(tasks) == 3
        status, created = request("POST", "/tasks", {"title": "Survive a restart"})
        assert status == 201
    path = f"/tasks/{created['id']}"
    print(f"Run 1: 3 seeded tasks; created task {created['id']} (201)")

    with server(db_file):
        status, tasks = request("GET", "/tasks")
        assert status == 200 and len(tasks) == 4, "seed must not run twice"
        assert created in tasks
        status, updated = request("PUT", path, {"done": True})
        assert status == 200 and updated["done"] is True
    print("Run 2: 4 tasks (no duplicated seed); task still there; marked done (200)")

    with server(db_file):
        assert request("GET", path) == (200, updated)
        assert request("DELETE", path) == (204, None)
    print("Run 3: done=true survived the restart; deleted (204)")

    with server(db_file):
        status, body = request("GET", path)
        assert status == 404 and body == {"error": f"Task {created['id']} not found"}
        assert len(request("GET", "/tasks")[1]) == 3
    print("Run 4: the deletion survived the restart (404); 3 tasks left")

print("Persistence confirmed across four real server processes.")

"""Prove full-stack persistence across `docker compose down` and `docker compose up`.

Creates a task against the running Compose API, stops and removes all containers
(`docker compose down`, keeping the named volume), starts the stack again, and
verifies that POST, PUT, and DELETE all survive full-stack restarts.
"""
import json
import subprocess
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
BASE = "http://127.0.0.1:8000"


def request(method, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = Request(
        BASE + path,
        data=data,
        method=method,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urlopen(req, timeout=5) as response:
            payload = response.read()
            return response.status, json.loads(payload) if payload else None
    except HTTPError as error:
        return error.code, json.loads(error.read())


def compose(*args):
    subprocess.run(["docker", "compose", *args], cwd=ROOT, check=True)


compose("up", "-d", "--wait")
status, before = request("GET", "/tasks")
assert status == 200 and len(before) >= 3

status, created = request("POST", "/tasks", {"title": "Survive full-stack restart"})
assert status == 201
path = f"/tasks/{created['id']}"
print(f"Step 1: created task {created['id']} (201)")

compose("down")
compose("up", "-d", "--wait")
status, after_create = request("GET", path)
assert status == 200 and after_create == created
status, updated = request("PUT", path, {"done": True})
assert status == 200 and updated["done"] is True
print("Step 2: task survived docker compose down + up; marked done (200)")

compose("down")
compose("up", "-d", "--wait")
assert request("GET", path) == (200, updated)
assert request("DELETE", path) == (204, None)
print("Step 3: done=true survived docker compose down + up; deleted (204)")

compose("down")
compose("up", "-d", "--wait")
status, err = request("GET", path)
assert status == 404 and err == {"error": f"Task {created['id']} not found"}
print("Step 4: deletion survived docker compose down + up (404)")
print("Full-stack Docker Compose persistence confirmed.")

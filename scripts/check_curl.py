"""Ejecuta el ciclo CRUD con curl -i contra el servidor real."""
import json
import argparse
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--base-url", default="http://127.0.0.1:8000")
parser.add_argument("--output", default="docs/curl-output.txt")
options = parser.parse_args()
transcript = []


def call(method, path, expected, body=None):
    args = ["curl", "-sS", "-i", "--max-time", "10", "-X", method,
            f"{options.base_url}{path}"]
    if body is not None:
        args += ["-H", "Content-Type: application/json", "-d", json.dumps(body)]
    result = subprocess.run(args, capture_output=True, text=True, check=True).stdout
    transcript.append(f"{method} {path}\n{result}\n")
    headers, _, payload = result.partition("\n\n")
    status = int(headers.splitlines()[0].split()[1])
    assert status == expected, result
    print(method, path, status)
    if status == 204:
        assert not payload
        return None
    return json.loads(payload)


call("GET", "/", 200)
call("GET", "/health", 200)
created = call("POST", "/tasks", 201, {"title": "Tarea desde curl"})
path = f"/tasks/{created['id']}"
assert created in call("GET", "/tasks", 200)
assert call("GET", path, 200) == created
call("PUT", path, 200, {"title": "Tarea actualizada", "done": True})
call("DELETE", path, 204)
call("GET", path, 404)
call("POST", "/tasks", 400, {})
call("PUT", "/tasks/1", 400, {})
call("PUT", "/tasks/99", 404, {"done": True})
call("DELETE", "/tasks/99", 404)
(ROOT / options.output).write_text("\n".join(transcript), encoding="utf-8")

"""Show that new tasks disappear when the process restarts."""
import json
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
BASE = "http://127.0.0.1:8001"


def request(path, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = Request(BASE + path, data=data, headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=2) as response:
        return json.load(response)


@contextmanager
def server():
    process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "main:app", "--port", "8001"],
        cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(50):
            if process.poll() is not None:
                raise RuntimeError("The test server could not start")
            try:
                request("/health")
                break
            except (URLError, TimeoutError):
                time.sleep(0.1)
        else:
            raise RuntimeError("The server did not respond")
        yield
    finally:
        process.terminate()
        process.wait(timeout=5)


with server():
    request("/tasks", {"title": "This task disappears on restart"})
    assert len(request("/tasks")) == 4
with server():
    assert len(request("/tasks")) == 3
print("Real restart: 4 tasks before; 3 initial tasks after. Non-persistent memory confirmed.")

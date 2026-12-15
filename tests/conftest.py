import importlib.util
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def load_app(path: Path):
    """Import the application file as a brand-new module (like starting a new process)."""
    spec = importlib.util.spec_from_file_location("tested_app", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.app


@pytest.fixture
def db_file(tmp_path, monkeypatch):
    """Every test gets its own empty folder and database file."""
    path = tmp_path / "tasks.db"
    monkeypatch.setenv("TASKS_DB_PATH", str(path))
    monkeypatch.chdir(tmp_path)  # apps that hard-code "tasks.db" also land here
    return path


@pytest.fixture
def start_server(db_file):
    """Return a function that starts the app again; calling it twice simulates a restart."""
    clients = []

    def start():
        app_file = ROOT / os.environ.get("TASK_API_MODULE", "main.py")
        test_client = TestClient(load_app(app_file))
        test_client.__enter__()  # runs startup/lifespan code, if the app has any
        clients.append(test_client)
        return test_client.request

    yield start
    for test_client in clients:
        test_client.__exit__(None, None, None)


@pytest.fixture
def client(start_server):
    return start_server()

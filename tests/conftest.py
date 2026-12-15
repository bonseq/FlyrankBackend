import importlib.util
import os
import sys
from pathlib import Path
from urllib.parse import urlparse, urlunparse

from dotenv import load_dotenv
from fastapi.testclient import TestClient
import psycopg
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / ".env", override=False)


def _replace_db_name(url: str, db_name: str) -> str:
    parsed = urlparse(url)
    return urlunparse(parsed._replace(path=f"/{db_name}"))


def _resolve_test_db_url() -> str:
    if os.environ.get("TEST_DATABASE_URL"):
        return os.environ["TEST_DATABASE_URL"]
    base = os.environ.get("DATABASE_URL")
    if not base:
        raise RuntimeError("Set DATABASE_URL (in .env) or TEST_DATABASE_URL to run PostgreSQL tests.")
    db_name = urlparse(base).path.lstrip("/") or "tasks"
    test_name = db_name if db_name.endswith("_test") else f"{db_name}_test"
    return _replace_db_name(base, test_name)


@pytest.fixture(scope="session")
def test_db_url() -> str:
    """Create a disposable *_test PostgreSQL database once per test session."""
    url = _resolve_test_db_url()
    test_db_name = urlparse(url).path.lstrip("/")
    admin_url = _replace_db_name(url, "postgres")
    with psycopg.connect(admin_url, autocommit=True) as conn:
        exists = conn.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (test_db_name,)
        ).fetchone()
        if not exists:
            conn.execute(f'CREATE DATABASE "{test_db_name}"')
    return url


def load_app(path: Path):
    """Import the application file as a brand-new module (simulates starting a new process)."""
    spec = importlib.util.spec_from_file_location("tested_app", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.app


@pytest.fixture
def db_url(test_db_url, monkeypatch) -> str:
    """Give every test a completely clean PostgreSQL schema inside *_test."""
    monkeypatch.setenv("DATABASE_URL", test_db_url)
    with psycopg.connect(test_db_url, autocommit=True) as conn:
        conn.execute("DROP TABLE IF EXISTS tasks")
    return test_db_url


@pytest.fixture
def start_server(db_url):
    """Start the app against the clean test DB; calling it again simulates a restart."""
    clients = []

    def start():
        app_file = ROOT / os.environ.get("TASK_API_MODULE", "main.py")
        test_client = TestClient(load_app(app_file))
        test_client.__enter__()
        clients.append(test_client)
        return test_client.request

    yield start
    for test_client in clients:
        test_client.__exit__(None, None, None)


@pytest.fixture
def client(start_server):
    return start_server()

"""PostgreSQL-specific persistence tests. The A1 contract lives untouched in test_contract.py."""
import psycopg
import pytest

import database


def rows(db_url: str):
    with psycopg.connect(db_url) as conn:
        return conn.execute("SELECT id, title, done FROM tasks ORDER BY id").fetchall()


def test_table_is_created_and_seeded_automatically(db_url, start_server):
    start_server()
    assert rows(db_url) == [
        (1, "Study Python", False),
        (2, "Build my first API", False),
        (3, "Read the assignment", True),
    ]


def test_seed_runs_only_once_across_restarts(db_url, start_server):
    for _ in range(3):
        client = start_server()
    assert len(client("GET", "/tasks").json()) == 3
    assert len(rows(db_url)) == 3


def test_full_cycle_survives_restarts(start_server):
    created = start_server()("POST", "/tasks", json={"title": "Survive a restart"}).json()
    path = f"/tasks/{created['id']}"

    client = start_server()
    assert client("GET", path).json() == created
    assert len(client("GET", "/tasks").json()) == 4
    updated = client("PUT", path, json={"done": True}).json()

    client = start_server()
    assert client("GET", path).json() == updated == {**created, "done": True}
    assert client("DELETE", path).status_code == 204

    client = start_server()
    assert client("GET", path).status_code == 404


def test_api_writes_land_in_postgres(db_url, client):
    task = client("POST", "/tasks", json={"title": "Stored in Postgres"}).json()
    client("PUT", f"/tasks/{task['id']}", json={"done": True})
    assert (task["id"], "Stored in Postgres", True) in rows(db_url)


def test_changes_made_directly_in_postgres_show_up_in_the_api(db_url, client):
    with psycopg.connect(db_url, autocommit=True) as conn:
        conn.execute("UPDATE tasks SET done = TRUE")
    assert all(task["done"] is True for task in client("GET", "/tasks").json())
    with psycopg.connect(db_url, autocommit=True) as conn:
        conn.execute("DELETE FROM tasks WHERE done = TRUE")
    assert client("GET", "/tasks").json() == []


@pytest.mark.parametrize("title", ["'); DROP TABLE tasks; --", "Robert'); --", "100% done_"])
def test_parameterized_queries_store_input_as_plain_text(db_url, client, title):
    created = client("POST", "/tasks", json={"title": title})
    assert created.status_code == 201 and created.json()["title"] == title
    assert client("GET", f"/tasks/{created.json()['id']}").json()["title"] == title
    assert len(rows(db_url)) == 4


def test_ids_are_not_reused_after_restart(start_server):
    client = start_server()
    task_id = client("POST", "/tasks", json={"title": "Newest"}).json()["id"]
    client("DELETE", f"/tasks/{task_id}")
    client = start_server()
    assert client("POST", "/tasks", json={"title": "Next"}).json()["id"] == task_id + 1


def test_done_is_stored_as_real_postgres_boolean(db_url, client):
    with psycopg.connect(db_url) as conn:
        data_type = conn.execute(
            "SELECT data_type FROM information_schema.columns "
            "WHERE table_name = 'tasks' AND column_name = 'done'"
        ).fetchone()[0]
    assert data_type == "boolean"


def test_failed_seed_is_rolled_back(db_url, monkeypatch):
    """The seed is all-or-nothing: a failure on the third insert rolls back the transaction."""
    monkeypatch.setattr(
        database,
        "SEED_TASKS",
        [("One", False), ("Two", False), (None, False)],
    )
    with pytest.raises(psycopg.errors.NotNullViolation):
        database.init_db()
    with psycopg.connect(db_url) as conn:
        table_exists = conn.execute("SELECT to_regclass('public.tasks')").fetchone()[0]
    assert table_exists is None

"""SQLite-specific guarantees. The A1 contract lives untouched in test_contract.py."""
import sqlite3

import pytest

import database


def rows(db_file):
    with sqlite3.connect(db_file) as connection:
        return connection.execute("SELECT id, title, done FROM tasks ORDER BY id").fetchall()


def test_database_file_and_table_are_created_automatically(db_file, start_server):
    assert not db_file.exists()
    start_server()
    assert db_file.exists()
    assert rows(db_file) == [(1, "Study Python", 0), (2, "Build my first API", 0),
                             (3, "Read the assignment", 1)]


def test_seed_runs_only_once(db_file, start_server):
    for _ in range(3):  # three restarts
        client = start_server()
    assert len(client("GET", "/tasks").json()) == 3
    assert len(rows(db_file)) == 3


def test_full_cycle_survives_restarts(start_server):
    created = start_server()("POST", "/tasks", json={"title": "Survive a restart"}).json()
    path = f"/tasks/{created['id']}"

    client = start_server()
    assert client("GET", path).json() == created
    assert len(client("GET", "/tasks").json()) == 4  # seed was not repeated
    updated = client("PUT", path, json={"done": True}).json()

    client = start_server()
    assert client("GET", path).json() == updated == {**created, "done": True}
    assert client("DELETE", path).status_code == 204

    client = start_server()
    assert client("GET", path).status_code == 404


def test_api_writes_land_in_the_file(db_file, client):
    task = client("POST", "/tasks", json={"title": "Stored on disk"}).json()
    client("PUT", f"/tasks/{task['id']}", json={"done": True})
    assert (task["id"], "Stored on disk", 1) in rows(db_file)


def test_changes_made_directly_in_sqlite_show_up_in_the_api(db_file, client):
    """What happens when you run SQL in DB Browser while the server is running."""
    with sqlite3.connect(db_file) as connection:
        connection.execute("UPDATE tasks SET done = 1")
    assert all(task["done"] is True for task in client("GET", "/tasks").json())
    with sqlite3.connect(db_file) as connection:
        connection.execute("DELETE FROM tasks WHERE done = 1")
    assert client("GET", "/tasks").json() == []


@pytest.mark.parametrize("title", ["'); DROP TABLE tasks; --", "Robert'); --", "100% done_"])
def test_parameterized_queries_store_input_as_plain_text(db_file, client, title):
    created = client("POST", "/tasks", json={"title": title})
    assert created.status_code == 201 and created.json()["title"] == title
    assert client("GET", f"/tasks/{created.json()['id']}").json()["title"] == title
    assert len(rows(db_file)) == 4  # the table still exists and nothing else changed


def test_ids_are_not_reused_after_restart(start_server):
    client = start_server()
    task_id = client("POST", "/tasks", json={"title": "Newest"}).json()["id"]
    client("DELETE", f"/tasks/{task_id}")
    client = start_server()
    assert client("POST", "/tasks", json={"title": "Next"}).json()["id"] == task_id + 1


def test_done_is_stored_as_zero_or_one(db_file, client):
    with pytest.raises(sqlite3.IntegrityError):
        with sqlite3.connect(db_file) as connection:
            connection.execute("INSERT INTO tasks (title, done) VALUES ('Bad', 2)")


def test_failed_seed_is_rolled_back(db_file, monkeypatch):
    """The seed is all-or-nothing: a failure on the third insert leaves zero rows."""
    monkeypatch.setattr(database, "SEED_TASKS",
                        [("One", False), ("Two", False), (None, False)])  # NULL title fails
    with pytest.raises(sqlite3.IntegrityError):
        database.init_db()
    assert rows(db_file) == []

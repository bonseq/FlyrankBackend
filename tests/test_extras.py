"""Tests for optional SQL extras (search, filter, sort, stats) and database indexes."""
import sqlite3


def test_search_with_sql_like(client):
    client("POST", "/tasks", json={"title": "Buy milk"})
    client("POST", "/tasks", json={"title": "Buy almond MILK"})
    client("POST", "/tasks", json={"title": "Walk the dog"})

    results = client("GET", "/tasks", params={"search": "milk"}).json()
    assert [t["title"] for t in results] == ["Buy milk", "Buy almond MILK"]


def test_search_escapes_like_wildcards_and_sql_injection(client):
    client("POST", "/tasks", json={"title": "Save 100% today"})
    client("POST", "/tasks", json={"title": "Save 1000 today"})

    results = client("GET", "/tasks", params={"search": "100%"}).json()
    assert [t["title"] for t in results] == ["Save 100% today"]

    injection = client("GET", "/tasks", params={"search": "'; DROP TABLE tasks; --"})
    assert injection.status_code == 200
    assert injection.json() == []
    assert len(client("GET", "/tasks").json()) == 5


def test_filter_by_done_status(client):
    completed = client("GET", "/tasks", params={"done": "true"}).json()
    pending = client("GET", "/tasks", params={"done": "false"}).json()
    assert [t["title"] for t in completed] == ["Read the assignment"]
    assert [t["title"] for t in pending] == ["Study Python", "Build my first API"]


def test_sort_alphabetically_and_combined_filters(client):
    client("POST", "/tasks", json={"title": "apple pie"})
    tasks = client("GET", "/tasks", params={"sort": "title"}).json()
    assert [t["title"] for t in tasks] == [
        "apple pie",
        "Build my first API",
        "Read the assignment",
        "Study Python",
    ]

    combined = client(
        "GET", "/tasks", params={"search": "a", "done": "false", "sort": "title"}
    ).json()
    assert [t["title"] for t in combined] == ["apple pie", "Build my first API"]


def test_invalid_query_params_return_400(client):
    bad_done = client("GET", "/tasks", params={"done": "maybe"})
    assert bad_done.status_code == 400 and "error" in bad_done.json()

    bad_sort = client("GET", "/tasks", params={"sort": "random"})
    assert bad_sort.status_code == 400 and "error" in bad_sort.json()


def test_stats_computed_in_sql(client):
    assert client("GET", "/stats").json() == {"total": 3, "completed": 1, "pending": 2}

    created = client("POST", "/tasks", json={"title": "Finish Week 3"}).json()
    assert client("GET", "/stats").json() == {"total": 4, "completed": 1, "pending": 3}

    client("PUT", f"/tasks/{created['id']}", json={"done": True})
    assert client("GET", "/stats").json() == {"total": 4, "completed": 2, "pending": 2}

    for task in client("GET", "/tasks").json():
        client("DELETE", f"/tasks/{task['id']}")
    assert client("GET", "/stats").json() == {"total": 0, "completed": 0, "pending": 0}


def test_indexes_exist_and_query_plan_uses_done_index(db_file, client):
    with sqlite3.connect(db_file) as connection:
        indexes = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'index' AND tbl_name = 'tasks'"
            ).fetchall()
        }
        plan = " ".join(
            row[3]
            for row in connection.execute(
                "EXPLAIN QUERY PLAN SELECT id, title, done FROM tasks WHERE done = 1"
            ).fetchall()
        )
    assert "idx_tasks_done" in indexes
    assert "idx_tasks_title" in indexes
    assert "idx_tasks_done" in plan

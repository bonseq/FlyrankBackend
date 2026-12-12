import pytest


def test_root_health_and_seed(client):
    assert client("GET", "/").json() == {"name": "Task API", "version": "1.0", "endpoints": ["/tasks"]}
    assert client("GET", "/health").json() == {"status": "ok"}
    tasks = client("GET", "/tasks").json()
    assert len(tasks) == 3
    assert len({t["id"] for t in tasks}) == 3
    assert all(type(t["done"]) is bool for t in tasks)


def test_complete_crud(client):
    r = client("POST", "/tasks", json={"title": "Comprar leche"})
    assert r.status_code == 201
    task = r.json()
    assert task["done"] is False
    path = f"/tasks/{task['id']}"
    assert client("GET", path).json() == task
    assert task in client("GET", "/tasks").json()
    r = client("PUT", path, json={"title": "Comprar pan"})
    assert r.status_code == 200 and r.json()["title"] == "Comprar pan"
    r = client("PUT", path, json={"done": True})
    assert r.status_code == 200 and r.json()["done"] is True
    assert r.json()["title"] == "Comprar pan"
    r = client("DELETE", path)
    assert r.status_code == 204 and r.content == b""
    assert client("GET", path).status_code == 404
    assert all(t["id"] != task["id"] for t in client("GET", "/tasks").json())
    assert client("POST", "/tasks", json={"title": "Nueva"}).json()["id"] > task["id"]


@pytest.mark.parametrize("method", ["GET", "PUT", "DELETE"])
def test_unknown_id(client, method):
    kwargs = {"json": {"done": True}} if method == "PUT" else {}
    r = client(method, "/tasks/99", **kwargs)
    assert r.status_code == 404
    assert r.json() == {"error": "Task 99 not found"}


@pytest.mark.parametrize("body", [{}, {"title": ""}, {"title": "  "}, {"title": None},
                                  {"title": 1}, {"title": True}, [], "texto",
                                  {"title": "Bien", "id": 20}, {"title": "Bien", "done": True}])
def test_invalid_post(client, body):
    before = client("GET", "/tasks").json()
    r = client("POST", "/tasks", json=body)
    assert r.status_code == 400 and isinstance(r.json().get("error"), str)
    assert client("GET", "/tasks").json() == before


@pytest.mark.parametrize("body", [{}, {"title": ""}, {"title": "  "}, {"title": None},
                                  {"title": 123}, {"done": None}, {"done": "false"},
                                  {"done": 1}, {"id": 2}, {"title": "Bien", "done": "true"}, []])
def test_invalid_put(client, body):
    before = client("GET", "/tasks/1").json()
    r = client("PUT", "/tasks/1", json=body)
    assert r.status_code == 400 and isinstance(r.json().get("error"), str)
    assert client("GET", "/tasks/1").json() == before


@pytest.mark.parametrize("method,path", [("POST", "/tasks"), ("PUT", "/tasks/1")])
def test_missing_and_malformed_body(client, method, path):
    for kwargs in [{}, {"content": "{", "headers": {"Content-Type": "application/json"}}]:
        r = client(method, path, **kwargs)
        assert r.status_code == 400 and "error" in r.json()


def test_trim_and_combined_update(client):
    assert client("POST", "/tasks", json={"title": "  Comprar pan  "}).json()["title"] == "Comprar pan"
    r = client("PUT", "/tasks/1", json={"title": "  Listo  ", "done": True})
    assert r.status_code == 200
    assert r.json() == {"id": 1, "title": "Listo", "done": True}


def test_swagger_contract(client):
    assert client("GET", "/docs").status_code == 200
    schema = client("GET", "/openapi.json").json()
    expected = {"/": ["get"], "/health": ["get"], "/tasks": ["get", "post"],
                "/tasks/{task_id}": ["get", "put", "delete"]}
    for path, methods in expected.items():
        for method in methods:
            operation = schema["paths"][path][method]
            assert operation.get("description")
            assert "422" not in operation["responses"]
    assert "201" in schema["paths"]["/tasks"]["post"]["responses"]
    assert "204" in schema["paths"]["/tasks/{task_id}"]["delete"]["responses"]


def test_non_numeric_id(client):
    r = client("GET", "/tasks/abc")
    assert r.status_code == 400 and "error" in r.json()

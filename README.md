# Task API — now backed by SQLite

A to-do list API built with Python and FastAPI. It creates, reads, updates and deletes tasks (CRUD).

**Week 3 change:** the tasks no longer live in a Python list. They are stored in a **SQLite database file, `tasks.db`**, so they **survive a server restart**. The endpoints, request bodies, responses and status codes are exactly the same as in Assignment 1 — only the storage layer underneath changed.

```text
Assignment 1:   Client  ->  API  ->  a list in memory
Assignment 2:   Client  ->  API  ->  SQLite database (tasks.db)
```

**Authorship:** implementation and documentation were generated with AI assistance at the student's request. The commits record the real stages of this assisted build. The student is expected to review and understand the code before submitting it.

## Run it — one command

Requirements: Python 3.10+ (tested with 3.12) with `venv` and `pip`. On Ubuntu, if missing: `sudo apt install python3-venv python3-pip`.

```bash
bash run.sh
```

The script creates `.venv` if needed, installs the dependencies and starts Uvicorn on http://127.0.0.1:8000. On the first start the app **creates `tasks.db`, the `tasks` table and three example tasks automatically** — there is no manual database setup. `Ctrl+C` stops the server.

Manual alternative (also works on Windows with `.venv\Scripts\python`):

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

- Swagger UI: http://localhost:8000/docs
- OpenAPI JSON: http://localhost:8000/openapi.json

## Why SQLite?

- **A single file.** The whole database is `tasks.db`. No database server to install, start or configure.
- **Zero setup and $0.** `sqlite3` ships with Python's standard library, so there is no new dependency.
- **Survives restarts.** Data is written to disk instead of living in the process's memory.
- **Real SQL.** The same `SELECT` / `INSERT` / `UPDATE` / `DELETE` used by bigger databases such as PostgreSQL.

SQLite is a great fit for a single-server project like this one. A system with many servers writing at the same time would move to a client/server database such as PostgreSQL — and, thanks to the separate storage layer, the routes would not need to change.

## Where the database lives

| Item | Value |
|---|---|
| File | `tasks.db`, next to `main.py` |
| Created | Automatically on startup, if it does not exist |
| Git | **Ignored** (`.gitignore`), so every clone starts with a fresh database and the three example tasks |
| Override | Set `TASKS_DB_PATH=/some/path/tasks.db` (the tests use this to get a temporary database) |
| Reset | Stop the server, delete `tasks.db`, start again |

Schema created by `database.py`:

```sql
CREATE TABLE IF NOT EXISTS tasks (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT    NOT NULL,
    done  INTEGER NOT NULL DEFAULT 0 CHECK (done IN (0, 1))
);
CREATE INDEX IF NOT EXISTS idx_tasks_done ON tasks (done);
CREATE INDEX IF NOT EXISTS idx_tasks_title ON tasks (title COLLATE NOCASE);
```

- **Why indexes?** An index is a sorted lookup structure (like a book's index) that lets SQLite find matching rows (`WHERE done = ?`) or read them in alphabetical order (`ORDER BY title`) without scanning every row in the table.

- SQLite has no separate boolean type: `done` is stored as `0` / `1` and converted back to `false` / `true` before it is returned as JSON.
- `AUTOINCREMENT` guarantees that ids are **never reused**, even after deleting the newest task. This keeps the Assignment 1 rule ("ids are not reused").
- The three example tasks are inserted **only when the table is empty** (`SELECT COUNT(*)` first), wrapped in a single `BEGIN IMMEDIATE` transaction so seeding is all-or-nothing — if an insert fails halfway or two processes start together, you never end up with partial or duplicated seed rows. Restarting never duplicates them. If you delete every task, the next start seeds the examples again.

## How the code is organised

| File | Responsibility |
|---|---|
| `main.py` | HTTP layer: routes, status codes, error format. **It contains no SQL.** |
| `database.py` | Storage layer: connection, schema, seed and every SQL query |
| `models.py` | Pydantic models: input validation and response shape (unchanged from A1) |
| `run.sh` | Prepare the environment and start the server with one command |
| `tests/` | API contract tests (unchanged from A1) and persistence tests |
| `scripts/` | Real-server checks: curl cycle, restarts, SQL by hand, Swagger |
| `docs/` | Logs, screenshots and the verification record |
| `ai-version/` | AI-generated variants kept apart for the "AI vs me" comparisons |

The migration only replaced the body of each route: instead of searching a list, the route calls a function from `database.py`. For example:

```python
@app.get("/tasks/{task_id}", response_model=Task, ...)
def get_task(task_id: int):
    task = db.get_task(task_id)          # SELECT id, title, done FROM tasks WHERE id = ?
    if task is None:
        raise not_found(task_id)          # 404 {"error": "Task 7 not found"}
    return task
```

The route functions changed from `async def` to `def`. `sqlite3` is blocking, and FastAPI runs plain `def` routes in a thread pool, so a database call never blocks the event loop.

### Safe SQL: parameterized queries only

Every query passes user values separately through `?` placeholders. Nothing typed by a client is ever concatenated into the SQL text:

```python
connection.execute("UPDATE tasks SET title = ?, done = ? WHERE id = ?", (title, int(done), task_id))
```

A title such as `'); DROP TABLE tasks; --` is stored as plain text. A test checks exactly that.

## Endpoints (same contract as Assignment 1)

| Method | Path | Function | Success | Errors |
|---|---|---|---|---|
| GET | `/` | Name, version and main resource | 200 | — |
| GET | `/health` | Server status | 200 | — |
| GET | `/tasks` | All tasks (optional `?search=`, `?done=`, `?sort=title`) | 200 | 400 invalid query param |
| GET | `/stats` | Task counts (`total`, `completed`, `pending`) computed in SQL | 200 | — |
| GET | `/tasks/{task_id}` | One task by id | 200 | 400 invalid id; 404 not found |
| POST | `/tasks` | Create with `title` | 201 | 400 invalid body |
| PUT | `/tasks/{task_id}` | Update `title` and/or `done` | 200 | 400 invalid data; 404 not found |
| DELETE | `/tasks/{task_id}` | Delete | 204, no body | 400 invalid id; 404 not found |

| Endpoint | SQL behind it |
|---|---|
| `GET /tasks` | `SELECT id, title, done FROM tasks [WHERE ...] ORDER BY ...` |
| `GET /stats` | `SELECT COUNT(*), COUNT(CASE WHEN done = 1 ...), COUNT(CASE WHEN done = 0 ...) FROM tasks` |
| `GET /tasks/{id}` | `SELECT id, title, done FROM tasks WHERE id = ?` |
| `POST /tasks` | `INSERT INTO tasks (title, done) VALUES (?, ?)` |
| `PUT /tasks/{id}` | `SELECT ... WHERE id = ?` then `UPDATE tasks SET title = ?, done = ? WHERE id = ?`, in one transaction |
| `DELETE /tasks/{id}` | `DELETE FROM tasks WHERE id = ?` (0 rows deleted → 404) |

### Optional SQL extras

All filtering, searching, sorting and counting happen inside SQLite, never in a Python loop:

```bash
curl -i "http://localhost:8000/tasks?search=python"
curl -i "http://localhost:8000/tasks?done=true"
curl -i "http://localhost:8000/tasks?done=false&sort=title"
curl -i "http://localhost:8000/stats"
```

- `search` uses `WHERE title LIKE ? ESCAPE '\'` and escapes `%`, `_` and `\` so user input cannot act as an unintended wildcard or SQL injection.
- `done` uses `WHERE done = ?` (backed by `idx_tasks_done`).
- `sort=title` uses `ORDER BY title COLLATE NOCASE, id` (backed by `idx_tasks_title`); omitting `sort` keeps the Assignment 1 `ORDER BY id` order.
- `GET /stats` computes `total`, `completed` and `pending` in one SQL `SELECT COUNT(...)` query.

### Validation rules (unchanged)

- `POST` requires `{"title": "Buy milk"}`. The database assigns the id; `done` starts as `false`.
- `title` must be a string and cannot be empty after trimming leading and trailing spaces.
- `PUT` accepts `title`, `done` or both. Omitted fields keep their value, so `{"done": true}` keeps the title.
- `done` only accepts the JSON booleans `true` and `false` — not `"true"`, `0` or `1`.
- `null`, empty bodies, malformed JSON and unknown fields (such as `id`) are rejected.
- Invalid data: `400` with `{"error": "explanation"}`. Unknown id: `404` with, for example, `{"error": "Task 99 not found"}` — the same message format as Assignment 1.

## Try it with curl

With the server running, in another terminal:

```bash
curl -i http://localhost:8000/tasks
curl -i -X POST http://localhost:8000/tasks -H 'Content-Type: application/json' -d '{"title":"Buy milk"}'
curl -i -X PUT http://localhost:8000/tasks/4 -H 'Content-Type: application/json' -d '{"done":true}'
curl -i -X DELETE http://localhost:8000/tasks/4
curl -i http://localhost:8000/tasks/4
```

Replace `4` with the id returned by POST. Real output from the SQLite version (full log in [docs/curl-output.txt](docs/curl-output.txt)):

```http
HTTP/1.1 201 Created
server: uvicorn
content-length: 46
content-type: application/json

{"id":4,"title":"Task from curl","done":false}
```

`scripts/check_curl.py` repeats the whole cycle (200, 201, 204, 400, 404) against a running server.

## Proof of persistence

Stop the server after creating a task, start it again and call `GET /tasks`: the task is still there. This is automated with **four real server processes** sharing one temporary database:

```bash
.venv/bin/python scripts/check_restart.py
```

```text
Run 1: 3 seeded tasks; created task 4 (201)
Run 2: 4 tasks (no duplicated seed); task still there; marked done (200)
Run 3: done=true survived the restart; deleted (204)
Run 4: the deletion survived the restart (404); 3 tasks left
Persistence confirmed across four real server processes.
```

In Assignment 1 the same experiment lost the new task, because the list lived in the process's memory.

## SQL by hand (Stage 4)

`tasks.db` can be opened in [DB Browser for SQLite](https://sqlitebrowser.org/) while the API is running. These are the queries run by hand in its **Execute SQL** tab:

```sql
SELECT * FROM tasks;                -- list every task
SELECT * FROM tasks WHERE done = 1; -- only completed tasks
SELECT COUNT(*) FROM tasks;         -- how many tasks are there?
UPDATE tasks SET done = 1;          -- mark every task completed
DELETE FROM tasks WHERE done = 1;   -- delete all completed tasks
```

**Example:** `SELECT * FROM tasks WHERE done = 1;` returned a single row, `(3, 'Read the assignment', 1)` — the only seeded task that starts completed.

After `UPDATE tasks SET done = 1;` the very next `GET /tasks` returned every task with `"done": true`, without restarting the server: the API and DB Browser read **the same file**, so there is nothing to sync. The same session is reproducible with `scripts/sql_by_hand.py` (log in [docs/sql-by-hand.txt](docs/sql-by-hand.txt)).

> **DB Browser screenshot:** Open `tasks.db` in DB Browser for SQLite (Browse Data -> `tasks` table) and save the screenshot as `docs/db-browser.png` before final submission. In DB Browser, click **Write Changes** (or `Ctrl+S`) after an `UPDATE` or `DELETE`; until then the change is not saved to the file and the API will not see it.

## Automated tests

```bash
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
```

| File | What it proves |
|---|---|
| `tests/test_contract.py` | The 31 Assignment 1 contract tests, **unchanged**, now running against SQLite |
| `tests/test_persistence.py` | Database created automatically, seed runs once, data survives a restart, parameterized queries, transactions |
| `tests/test_extras.py` | SQL `LIKE` search, `done` filter, alphabetical sort, `GET /stats`, and `idx_tasks_done` / `idx_tasks_title` indexes |

Each test gets its own temporary `tasks.db` (through `TASKS_DB_PATH`), so tests never touch your real data. A "restart" in the tests imports the application again as a brand-new module pointing at the same file.

### Why identical tests prove storage is an implementation detail

The contract tests only speak HTTP: they send requests and check status codes and JSON. They know nothing about lists or tables. The **same 31 tests passed before (memory) and after (SQLite)**. From the client's point of view nothing changed — which is exactly what "storage is an implementation detail" means. Only `tests/conftest.py` changed, to give every test a clean temporary database.

## AI vs me (Stage 6 — SQLite rematch)

Both AI-generated SQLite variants live quarantined in `ai-version/a2-sqlite/` (`initial.py` and `main.py`) so the hand-staged submission (`main.py` + `database.py` + `models.py`) stays untouched. Full prompts are saved in [ai-version/a2-sqlite/PROMPTS.md](ai-version/a2-sqlite/PROMPTS.md) and the storage diff is saved in [docs/ai-diff.patch](docs/ai-diff.patch).

### Full initial prompt

> Migrate an in-memory FastAPI task CRUD API in Python to SQLite using the standard-library `sqlite3` module. Store the database in a file named `tasks.db`. Create the `tasks` table automatically if it is missing with columns `id` (integer primary key), `title` (text), and `done` (boolean stored as 0/1). Seed three example tasks only when the table is empty so restarting does not duplicate them. Keep all existing endpoints with identical behavior: `GET /` (`{"name": "Task API", "version": "1.0", "endpoints": ["/tasks"]}`), `GET /health` (`{"status": "ok"}`), `GET /tasks`, `GET /tasks/{task_id}`, `POST /tasks` (201, `done: false`), `PUT /tasks/{task_id}` (200, update `title` and/or `done`), and `DELETE /tasks/{task_id}` (204, empty body). Return 400 on invalid input and 404 when a task id does not exist. Use parameterized queries (`?` placeholders) for every SQL statement so user input is never concatenated into SQL strings. Deliver a single self-contained file.

### Concrete differences found (`pytest` + `git diff --no-index`)

Running the same 41 HTTP contract and SQLite persistence tests against both quarantined variants produced **10 passed / 31 failed** for `initial.py` ([docs/ai-initial-tests.txt](docs/ai-initial-tests.txt)) and **41 passed / 0 failed** for the rematch `main.py` ([docs/ai-rematch-tests.txt](docs/ai-rematch-tests.txt)):

| Difference | `ai-version/a2-sqlite/initial.py` | Main (`database.py` + `main.py`) & rematch |
|---|---|---|
| Primary key & id reuse | `INTEGER PRIMARY KEY` without `AUTOINCREMENT`: deleting the last task lets SQLite reuse its id after a restart | `INTEGER PRIMARY KEY AUTOINCREMENT`: ids are never reused |
| `done` constraint | No `CHECK` constraint — any integer (e.g. `2`) is accepted directly in SQLite | `CHECK (done IN (0, 1))` enforced at the database level |
| Connection lifecycle | `with sqlite3.connect(...)` commits/rolls back but **does not close** the connection handle | Context manager explicitly closes every connection in `finally` |
| Transaction safety | Implicit transactions; two processes starting together can both count `0` and double-seed | Explicit `BEGIN IMMEDIATE` transaction for seeding and read-then-update `PUT` |
| Concurrency | `async def` routes calling blocking `sqlite3` directly on the event loop | Plain `def` routes so FastAPI runs blocking SQLite calls in its thread pool |
| HTTP error contract | Returns `422` and `{"detail": ...}` for validation / `404`; accepts `PUT {}` and string booleans | Returns `400` / `404` with `{"error": ...}`, strips `422` from OpenAPI, strict types |

- **What the AI did better:** `initial.py` initialized the database inside a FastAPI `@asynccontextmanager` `lifespan` hook instead of running `init_db()` at module import time — that keeps importing the module side-effect-free until the server actually starts.
- **What it got wrong or quietly ignored:** It used `with sqlite3.connect(...)` assuming that closes the SQLite connection (in Python's `sqlite3`, the context manager only commits/rolls back and leaves the file descriptor open), kept `async def` around blocking disk I/O, omitted `AUTOINCREMENT` (breaking non-reusable ids across restarts), and left FastAPI's default `422` and `detail` key instead of the requested `400` / `error` contract.
- **What the initial prompt forgot to specify (and what the AI silently decided):** The first prompt did not mention `AUTOINCREMENT`, `CHECK (done IN (0, 1))`, explicit `BEGIN IMMEDIATE` transactions, `TASKS_DB_PATH` configurability, strict Pydantic types, `extra="forbid"`, rejecting empty `PUT {}`, or the exact `{"error": "Task N not found"}` JSON shape — so the AI silently fell back to SQLite and FastAPI defaults for every one of those choices.
- **Rematch:** Tightening the prompt to explicitly state `AUTOINCREMENT`, `CHECK (done IN (0, 1))`, `BEGIN IMMEDIATE` transactions, explicit connection closing, `def` handlers, and the strict `400`/`error` contract turned 10/41 passing tests into **41/41** (plus passing `scripts/check_curl.py` on port 8002, saved in [docs/ai-curl-output.txt](docs/ai-curl-output.txt)).

## Assignment 1 history

The in-memory version, its AI comparison and its evidence are kept for reference:

- [Assignment 1 AI comparison](ai-version/a1-in-memory/AI_VS_ME.md) and its prompts in `ai-version/a1-in-memory/`.
- Logs, verification record and Swagger screenshot in [docs/a1/](docs/a1/).

## References

- [Python `sqlite3` documentation](https://docs.python.org/3/library/sqlite3.html)
- [Appropriate uses for SQLite](https://www.sqlite.org/whentouse.html)
- [SQLite AUTOINCREMENT](https://www.sqlite.org/autoinc.html)
- [Bobby Tables — preventing SQL injection](https://bobby-tables.com/python)
- [FastAPI — concurrency and `async def`](https://fastapi.tiangolo.com/async/)

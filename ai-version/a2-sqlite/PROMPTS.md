# Assignment 2 — prompts for the SQLite AI rematch

These prompts were used for the quarantined SQLite comparison in `ai-version/a2-sqlite/`.

## Initial prompt (`initial.py`)

> Migrate an in-memory FastAPI task CRUD API in Python to SQLite using the standard-library `sqlite3` module. Store the database in a file named `tasks.db`. Create the `tasks` table automatically if it is missing with columns `id` (integer primary key), `title` (text), and `done` (boolean stored as 0/1). Seed three example tasks only when the table is empty so restarting does not duplicate them. Keep all existing endpoints with identical behavior: `GET /` (`{"name": "Task API", "version": "1.0", "endpoints": ["/tasks"]}`), `GET /health` (`{"status": "ok"}`), `GET /tasks`, `GET /tasks/{task_id}`, `POST /tasks` (201, `done: false`), `PUT /tasks/{task_id}` (200, update `title` and/or `done`), and `DELETE /tasks/{task_id}` (204, empty body). Return 400 on invalid input and 404 when a task id does not exist. Use parameterized queries (`?` placeholders) for every SQL statement so user input is never concatenated into SQL strings. Deliver a single self-contained file.

Resulting file: `initial.py`.

## Improved rematch prompt (`main.py`)

> Migrate the FastAPI Task API in Python to SQLite (`sqlite3`) in a single self-contained file that satisfies the exact Assignment 1 HTTP contract and Assignment 2 persistence rules. Store the database at `os.environ.get("TASKS_DB_PATH", "tasks.db")` and initialize it automatically on startup. Create `tasks` with `id INTEGER PRIMARY KEY AUTOINCREMENT` (so deleted ids are never reused, even across restarts), `title TEXT NOT NULL`, and `done INTEGER NOT NULL DEFAULT 0 CHECK (done IN (0, 1))`. Wrap checking `SELECT COUNT(*)` and seeding the three example tasks in an explicit `BEGIN IMMEDIATE` transaction so seeding is all-or-nothing and never duplicates rows. Use parameterized queries (`?`) everywhere and wrap `PUT`'s read-then-update inside a `BEGIN IMMEDIATE` transaction. Use plain `def` route handlers for blocking `sqlite3` calls. Enforce strict Pydantic validation (`extra="forbid"`, `str_strip_whitespace=True`, strict `str` non-empty `title`, strict `bool` `done`, reject empty `PUT {}` and explicit `null`). Map all validation errors (including non-numeric ids) to HTTP `400` with `{"error": "..."}`, remove `422` from the OpenAPI schema, return `404` with `{"error": "Task N not found"}`, return `204` with zero bytes on `DELETE`, and include endpoint descriptions in Swagger.

Resulting file: `main.py`.

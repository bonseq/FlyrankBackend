# Assignment 3 — prompts for the containerized PostgreSQL AI rematch

These prompts were used for the quarantined comparison in `ai-version/a3-postgres/`.

## Initial prompt (`initial/`)

> Containerize a Python FastAPI task CRUD API backed by PostgreSQL using `psycopg`. Create the `tasks` table automatically (`id`, `title`, `done`) if it is missing and seed three example tasks only when the table is empty. Keep all endpoints (`GET /`, `GET /health`, `GET /tasks`, `GET /tasks/{task_id}`, `POST /tasks` returning 201, `PUT /tasks/{task_id}` returning 200, and `DELETE /tasks/{task_id}` returning 204 with empty body), using parameterized queries (`%s`). Return 400 on invalid input and 404 when a task id does not exist. Provide a `Dockerfile` and `compose.yaml` so `docker compose up` starts the API and PostgreSQL together with data persistence.

Resulting folder: `initial/`.

## Improved rematch prompt (`rematch/`)

> Containerize the Python FastAPI Task API backed by PostgreSQL (`psycopg` 3) with a `Dockerfile`, `compose.yaml`, and self-contained `main.py`. Never hardcode credentials in `compose.yaml`: require `${POSTGRES_USER}`, `${POSTGRES_PASSWORD:?...}`, and `${POSTGRES_DB}` from `.env` and pass `DATABASE_URL` pointing to service hostname `db:5432`. Mount a named volume (`taskdata:/var/lib/postgresql/data`) on Postgres and configure a `pg_isready` healthcheck with `depends_on: db: condition: service_healthy` on `api`. Use a multi-stage non-root `Dockerfile`. In `main.py`, initialize `tasks` (`id SERIAL PRIMARY KEY`, `title TEXT NOT NULL`, `done BOOLEAN NOT NULL DEFAULT FALSE`) and seed the 3 example tasks atomically under `pg_advisory_xact_lock`. Use `%s` parameterized queries everywhere, `INSERT ... RETURNING`, transactional `SELECT ... FOR UPDATE` + `UPDATE` on `PUT`, plain `def` route handlers, strict Pydantic validation (`extra="forbid"`, trimmed non-empty strict `str` title, strict `bool` done, reject `PUT {}` and `null`), map all validation errors to `400` with `{"error": "..."}` (strip `422` from OpenAPI), return `404` with `{"error": "Task N not found"}`, and keep `GET /health` returning `{"status": "ok"}` after checking `SELECT 1`.

Resulting folder: `rematch/`.

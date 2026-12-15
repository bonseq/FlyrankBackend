# Task API — Containerized PostgreSQL Stack

A to-do list API built with Python and FastAPI, now backed by a real **PostgreSQL 16** server running in **Docker** and started with a single **`docker compose up`** command.

This is the **third storage swap** in the same repository — and the HTTP API on top never changed:

```text
Assignment 1 (Week 2):  Client  ->  API (main.py)  ->  in-memory Python list   (lost on restart)
Assignment 2 (Week 3):  Client  ->  API (main.py)  ->  SQLite (tasks.db)       (single file on disk)
Assignment 3 (Week 4):  Client  ->  API (main.py)  ->  PostgreSQL in Docker    (real DB server + volume)
```

**Honest layering note:** Moving from SQLite to PostgreSQL changed **only `database.py`** (plus `sql/init.sql`, `.env.example`, `Dockerfile`, and `compose.yaml`). During Stages 0–5, **`main.py` routes and `models.py` did not change by a single line**, and all **31 Assignment 1 contract tests (`tests/test_contract.py`) passed unchanged** against PostgreSQL.

## Quick start — one command

Requirements: **Docker** with **Docker Compose** (free; no local PostgreSQL install needed).

```bash
cp .env.example .env
docker compose up --build
```

Run in the background with `docker compose up --build -d --wait`, and stop with `docker compose down` (your data stays safe in the `taskdata` Docker volume).

- **API:** http://localhost:8000/tasks
- **Swagger UI:** http://localhost:8000/docs
- **OpenAPI JSON:** http://localhost:8000/openapi.json

On first startup, the API connects to PostgreSQL using `DATABASE_URL`, executes `sql/init.sql` (`CREATE TABLE IF NOT EXISTS tasks ...`), and seeds three example tasks **only when the table is empty** (serialized with `pg_advisory_xact_lock` so concurrent startups never duplicate rows).

## Environment variables (`.env` vs `.env.example`)

Secrets never live in source code or Git history. `.env` is strictly **git-ignored**; `.env.example` is committed with safe local-development defaults:

| Variable | Purpose | Default in `.env.example` |
|---|---|---|
| `POSTGRES_USER` | PostgreSQL role name | `postgres` |
| `POSTGRES_PASSWORD` | PostgreSQL password (required by `compose.yaml`) | `local-dev-password` |
| `POSTGRES_DB` | Database name created automatically by Postgres | `tasks` |
| `POSTGRES_PORT` | Host port mapped to container port `5432` (change if `5432` is busy) | `5432` |
| `REDIS_PORT` | Host port mapped to Redis container port `6379` | `6379` |
| `API_PORT` | Host port mapped to container port `8000` | `8000` |
| `DATABASE_URL` | Connection string used when running Python directly on the host | `postgresql://postgres:local-dev-password@localhost:5432/tasks` |
| `REDIS_URL` | Redis URL used for startup `PING` and `/health/ready` | `redis://localhost:6379/0` |

Inside the Docker Compose network, `compose.yaml` constructs `DATABASE_URL` using the service hostname **`db`** (`...@db:5432/...`), not `localhost`.

### Running Postgres alone (Stage 0 reference)

```bash
docker run --name taskdb -e POSTGRES_PASSWORD=dev -e POSTGRES_DB=tasks \
  -p 5432:5432 -v taskdata:/var/lib/postgresql/data -d postgres:16-alpine
```

## Architecture and repository layout

| File | Responsibility |
|---|---|
| `main.py` | HTTP layer: routes, status codes, query params, error handlers. **Contains zero SQL.** |
| `database.py` | PostgreSQL repository: `psycopg` connection, `sql/init.sql` bootstrap, parameterized `%s` queries. |
| `sql/init.sql` | Idempotent PostgreSQL schema (`tasks` table + `idx_tasks_done` and `idx_tasks_title` indexes). |
| `models.py` | Pydantic models (`Task`, `TaskCreate`, `TaskUpdate`, `TaskStats`, `Error`). |
| `Dockerfile` | Multi-stage container recipe (builder + slim non-root runtime image). |
| `compose.yaml` | Multi-container stack (`api` + `db` with volume `taskdata` + `redis`, all with healthchecks). |
| `.env.example` | Committed template of required environment variables (`.env` is git-ignored). |
| `tests/` | `test_contract.py` (31 A1 tests unchanged), `test_persistence.py` (11), `test_extras.py` (7). |
| `scripts/` | Live verification scripts (`check_curl.py`, `check_restart.py`). |
| `docs/` | Live `curl` and `psql` transcripts (`docs/a1/` and `docs/a2/` archive earlier weeks). |
| `ai-version/` | Quarantined AI rematch comparisons (`a1-in-memory/`, `a2-sqlite/`). |

## Endpoints (unchanged HTTP contract)

| Method | Path | Purpose | Success | Errors |
|---|---|---|---|---|
| GET | `/` | Name, version and main resource | 200 | — |
| GET | `/health` | Server & DB health check (`SELECT 1`; `503` if DB unreachable) | 200 | 503 DB down |
| GET | `/health/ready` | Detailed readiness probe (`{"status":"ok","db":"ok","redis":"ok"}`) | 200 | 503 DB/Redis down |
| GET | `/tasks` | All tasks (optional `?search=`, `?done=`, `?sort=title`) | 200 | 400 invalid query param |
| GET | `/tasks/{task_id}` | Single task by id | 200 | 400 invalid id; 404 not found |
| POST | `/tasks` | Create with `title` (`INSERT ... RETURNING`) | 201 | 400 invalid body |
| PUT | `/tasks/{task_id}` | Update `title` and/or `done` (`SELECT ... FOR UPDATE` + `UPDATE`) | 200 | 400 invalid data; 404 not found |
| DELETE | `/tasks/{task_id}` | Delete task (`DELETE ... WHERE id = %s`) | 204 (empty) | 400 invalid id; 404 not found |
| GET | `/stats` | Task counts (`total`, `completed`, `pending`) via SQL `COUNT(*)` | 200 | — |

All SQL statements use `psycopg`'s `%s` parameterized placeholders so user input is never concatenated into SQL strings.

## Try it with `curl`

With the Compose stack running:

```bash
curl -i http://localhost:8000/tasks
curl -i -X POST http://localhost:8000/tasks -H 'Content-Type: application/json' -d '{"title":"Buy milk"}'
curl -i -X PUT http://localhost:8000/tasks/4 -H 'Content-Type: application/json' -d '{"done":true}'
curl -i -X DELETE http://localhost:8000/tasks/4
curl -i http://localhost:8000/tasks/4
```

Real captured output against the containerized API (full log in [docs/curl-output.txt](docs/curl-output.txt)):

```http
HTTP/1.1 201 Created
date: Tue, 15 Dec 2026 11:30:11 GMT
server: uvicorn
content-length: 46
content-type: application/json

{"id":5,"title":"Task from curl","done":false}
```

## Proof of persistence & database inspection

1. Created task `4` (`"Survive docker compose down"`) via `POST /tasks`.
2. Ran `docker compose down` (stopping and removing both `api` and `db` containers) and then `docker compose up -d --wait`.
3. Called `GET /tasks` and inspected PostgreSQL directly via `psql` (saved in [docs/psql-output.txt](docs/psql-output.txt)):

```text
$ docker compose exec -T db psql -U postgres -d tasks -c "\dt" -c "SELECT * FROM tasks ORDER BY id;"
         List of relations
 Schema | Name  | Type  |  Owner
--------+-------+-------+----------
 public | tasks | table | postgres
(1 row)

 id |            title            | done
----+-----------------------------+------
  1 | Study Python                | f
  2 | Build my first API          | f
  3 | Read the assignment         | t
  4 | Survive docker compose down | f
(4 rows)
```

Automate the full multi-restart CRUD proof (`POST` -> `down/up` -> `PUT` -> `down/up` -> `DELETE` -> `down/up` -> `404`) with:

```bash
.venv/bin/python scripts/check_restart.py
```

## Optional extras & stretch goals

### 1. Real database & Redis health checks (`GET /health` & `GET /health/ready`)

- `GET /health` runs `SELECT 1` against PostgreSQL (returning `503` if the database is unreachable) while keeping the `{"status": "ok"}` response shape so all 31 Assignment 1 contract tests pass unchanged.
- `GET /health/ready` runs `SELECT 1` against PostgreSQL and `PING` against Redis, returning `{"status": "ok", "db": "ok", "redis": "ok"}`.
- **What a load balancer does with a health check:** A load balancer polls the health endpoint on a schedule and stops routing traffic to any instance that fails to return `200`, keeping broken containers out of rotation until they recover.

### 2. Redis in `compose.yaml` (ready for caching/queues)

`compose.yaml` includes a `redis:7-alpine` service with a `redis-cli ping` healthcheck. On startup the API sends a `PING` to `REDIS_URL` (logging `Startup Redis PING: PONG`) and checks it in `GET /health/ready`.

### 3. Index `EXPLAIN ANALYZE` before vs after (50,000 rows)

Running `.venv/bin/python scripts/benchmark_index.py` (full output in [docs/explain-analyze.txt](docs/explain-analyze.txt)) against 50,000 seeded rows (500 completed) showed:

```text
BEFORE INDEX:
  Seq Scan on tasks_bench  (cost=0.00..809.00 rows=498) (actual time=0.008..1.500 rows=500)
  Rows Removed by Filter: 49500  |  Execution Time: 1.517 ms

AFTER INDEX (CREATE INDEX idx_tasks_bench_done ON tasks_bench (done)):
  Index Scan using idx_tasks_bench_done on tasks_bench (cost=0.29..64.61 rows=505)
  Execution Time: 0.243 ms   (~6.2x faster)
```

### 4. Multi-stage `Dockerfile` (image size before vs after)

Moving dependency installation into a `builder` stage and copying only `/opt/venv` (with `pip`, `ensurepip`, and `__pycache__` removed) into a non-root `runtime` stage reduced the built image size even after adding the `redis` client library:

- **Before (single-stage `Dockerfile`, Stage 4):** `233 MB`
- **After (multi-stage `Dockerfile`, non-root `appuser`):** `214 MB` (**19 MB smaller**)

### 5. Mortality experiment, database edition (why volumes exist)

Running `postgres:16-alpine` without `-v`, creating a table and inserting a row, removing the container with `docker rm -f`, and starting a new Postgres container showed `Did not find any relations` — every row died with the container's writable layer. Named volumes (like `taskdata:/var/lib/postgresql/data`) live outside the container lifecycle on the host disk, so replacing or upgrading the database container keeps all data intact.

## Automated tests

All tests run against a disposable `tasks_test` PostgreSQL database (created automatically from `DATABASE_URL` in `.env`, never touching your main `tasks` table):

```bash
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
```

| Test file | Cases | What it proves |
|---|---|---|
| `tests/test_contract.py` | 31 | Exact Assignment 1 HTTP contract — **zero lines changed** across memory, SQLite, and PostgreSQL |
| `tests/test_persistence.py` | 11 | Auto schema + single seed, restart survival, SQL injection safety, real `boolean` type, rollback |
| `tests/test_extras.py` | 9 | `ILIKE` search + wildcard escaping, `done` filter, alphabetical sort, `/stats`, Postgres indexes, `/health/ready` + `503` check |

### Why identical tests across three engines prove storage is an implementation detail

`tests/test_contract.py` only speaks HTTP. Those exact 31 tests passed against a Python list (A1), against SQLite (A2), and now against containerized PostgreSQL (A3) without modifying a single assertion. Keeping all SQL behind one repository module (`database.py`) isolates the rest of the application from how and where rows are stored.

## AI vs me (Stage 6 — containerized PostgreSQL rematch)

Both AI-generated stacks live quarantined in `ai-version/a3-postgres/` (`initial/` and `rematch/`) so the staged submission (`main.py`, `database.py`, `Dockerfile`, `compose.yaml`) stays untouched. Full prompts are in [ai-version/a3-postgres/PROMPTS.md](ai-version/a3-postgres/PROMPTS.md) and the `compose.yaml` / `Dockerfile` diff is in [docs/ai-diff.patch](docs/ai-diff.patch).

### Full initial prompt

> Containerize a Python FastAPI task CRUD API backed by PostgreSQL using `psycopg`. Create the `tasks` table automatically (`id`, `title`, `done`) if it is missing and seed three example tasks only when the table is empty. Keep all endpoints (`GET /`, `GET /health`, `GET /tasks`, `GET /tasks/{task_id}`, `POST /tasks` returning 201, `PUT /tasks/{task_id}` returning 200, and `DELETE /tasks/{task_id}` returning 204 with empty body), using parameterized queries (`%s`). Return 400 on invalid input and 404 when a task id does not exist. Provide a `Dockerfile` and `compose.yaml` so `docker compose up` starts the API and PostgreSQL together with data persistence.

### Concrete differences found (`pytest` + `git diff --no-index`)

Against the same 41 HTTP contract + PostgreSQL persistence tests, `initial/main.py` got **13 passed / 28 failed** ([docs/ai-initial-tests.txt](docs/ai-initial-tests.txt)), while the rematch `rematch/main.py` got **41 passed / 0 failed** ([docs/ai-rematch-tests.txt](docs/ai-rematch-tests.txt)):

| Area | `ai-version/a3-postgres/initial/` | Main stack & `rematch/` |
|---|---|---|
| Secrets in `compose.yaml` | Hardcodes `POSTGRES_PASSWORD: postgres` and `DATABASE_URL` in Git | Reads `${POSTGRES_PASSWORD:?...}` from git-ignored `.env` |
| Persistence volume | **Forgot `volumes:` on `db`** — `docker compose down` destroys all tasks | Named volume `taskdata:/var/lib/postgresql/data` |
| Startup ordering | `depends_on: [db]` without healthcheck (race before Postgres accepts connections) | `pg_isready` healthcheck + `condition: service_healthy` |
| Docker image | Full `python:3.12` (~1 GB) running as `root`, single-stage | Multi-stage `python:3.12-slim` (`214 MB`), non-root `appuser` |
| Concurrency & locking | `async def` calling blocking `psycopg`; unguarded seed & `PUT` | Plain `def` routes; `pg_advisory_xact_lock` seed; `SELECT ... FOR UPDATE` |
| HTTP error contract | Returns `422` and `{"detail": ...}`; accepts `PUT {}` and string booleans | Returns `400` / `404` with `{"error": ...}`, strips `422` from OpenAPI |

- **What the AI did better:** `initial/main.py` initialized Postgres inside FastAPI's `@asynccontextmanager` `lifespan` hook instead of at module import time, avoiding network I/O on `import main`.
- **What it got wrong or quietly ignored:** It omitted the named Postgres volume despite being asked for persistence, hardcoded `POSTGRES_PASSWORD: postgres` directly in `compose.yaml`, skipped the `pg_isready` healthcheck, used the full `python:3.12` base image as root, kept `async def` around blocking `psycopg` calls, and left FastAPI's default `422` / `detail` errors.
- **What the initial prompt forgot to specify:** It did not explicitly name `.env` substitution (`${POSTGRES_PASSWORD:?...}`), `condition: service_healthy`, a multi-stage non-root `Dockerfile`, `pg_advisory_xact_lock` / `FOR UPDATE`, `def` handlers, or the exact `400` / `{"error": ...}` contract — so the AI silently chose unsafe defaults.
- **Rematch:** Spelling out `.env`-only secrets, a named volume, `service_healthy`, multi-stage non-root Docker build, transactional locking, and the strict `400`/`error` contract fixed every compose/Docker defect and lifted the test score from **13/41 to 41/41**.

## Previous assignment history

- **Assignment 1 (in-memory):** [docs/a1/](docs/a1/) and [ai-version/a1-in-memory/](ai-version/a1-in-memory/).
- **Assignment 2 (SQLite):** [docs/a2/](docs/a2/) (including the DB Browser screenshot `docs/a2/db-browser.png`) and [ai-version/a2-sqlite/](ai-version/a2-sqlite/).

## References

- [Docker — Get started](https://docs.docker.com/get-started/)
- [Docker Compose documentation](https://docs.docker.com/compose/)
- [PostgreSQL official Docker image](https://hub.docker.com/_/postgres)
- [psycopg 3 — Basic usage & passing parameters](https://www.psycopg.org/psycopg3/docs/basic/usage.html)
- [The Twelve-Factor App — Config](https://12factor.net/config)

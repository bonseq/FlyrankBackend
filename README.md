# Task API — Backend Assignment

To-do list API built with Python and FastAPI. Allows creating, reading, updating, and deleting tasks (CRUD). Stores a list **in-memory only**: it does not use a database or write tasks to files.

**Authorship:** implementation and documentation generated with the assistance of Codex at the student's request. The commits record the actual stages of this assisted build; they do not represent independent manual work by the student.

## Install and Run

Requirements: Python 3.12 or higher with `venv` and `pip`, and an internet connection to download dependencies. On Ubuntu, if missing: `sudo apt install python3-venv python3-pip`.

From this repository's folder, run **a single command** on Linux/macOS:

```bash
bash run.sh
```

The script creates `.venv` if it does not exist, installs dependencies, and starts Uvicorn on `http://127.0.0.1:8000` (localhost). Leave that terminal open; `Ctrl+C` stops it. The first run takes longer because it downloads the dependencies.

You can also set up the environment manually:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

On Windows: create the environment with `py -m venv .venv`, install with `.venv\Scripts\python -m pip install -r requirements.txt`, and start with `.venv\Scripts\python -m uvicorn main:app --port 8000`.

## Endpoints

| Method | Path | Function | Success | Errors |
|---|---|---|---|---|
| GET | `/` | Name, version, and main resource | 200 | — |
| GET | `/health` | Server status | 200 | — |
| GET | `/tasks` | All tasks | 200 | — |
| GET | `/tasks/{task_id}` | Single task by id | 200 | 400 invalid id; 404 not found |
| POST | `/tasks` | Create with `title` | 201 | 400 invalid body |
| PUT | `/tasks/{task_id}` | Update `title` and/or `done` | 200 | 400 invalid data; 404 not found |
| DELETE | `/tasks/{task_id}` | Delete | 204, no body | 400 invalid id; 404 not found |

Interactive documentation: [Swagger UI](http://localhost:8000/docs).
Generated specification: [OpenAPI JSON](http://localhost:8000/openapi.json).

### Validation Rules

- `POST` requires `{"title": "Buy milk"}`. Assigns an incremental id and `done: false`.
- `title` must be a string and cannot be empty after trimming leading and trailing spaces.
- `PUT` accepts `title`, `done`, or both. Omitted fields keep their value. This follows the behavior requested in the assignment for PUT.
- In PUT, `{"done": true}` is allowed without sending a title; if a title is sent, it must be valid.
- `done` only accepts the JSON booleans `true` and `false`, not `"true"`, `"false"`, `0`, or `1`.
- `null`, empty bodies, malformed JSON, and unknown fields are not accepted.
- Ids are assigned by the server and cannot be modified. They are not reused during runtime.
- Invalid data: `400` and `{"error": "explanation"}`. Unknown id: `404` and, for example, `{"error": "Task 99 not found"}`.
- If both the body and the id are invalid at the same time, the body is validated first: it may return 400.

## Testing in Swagger

1. Open `/docs`, expand `POST /tasks`, and click **Try it out**.
2. Send `{"title": "Study backend"}` with **Execute**. It should respond 201.
3. Note the returned `id`; execute `GET /tasks` and verify that it appears.
4. In `PUT /tasks/{task_id}`, enter that id and send `{"done": true}`. It should respond 200.
5. In `DELETE /tasks/{task_id}`, enter that id and execute. It should respond 204 with no body.
6. Query that id with GET: it should respond 404.

Actual screenshot, taken after testing the cycle using Swagger's buttons:

![Swagger UI with all endpoints and an actual 201 response](docs/a1/swagger.png)

Swagger downloads its visual assets from a CDN; the browser needs an internet connection to load them. The local API can run offline once its dependencies are installed.

## Testing with curl

With the server running, use another terminal:

```bash
curl -i http://localhost:8000/health
curl -i -X POST http://localhost:8000/tasks -H 'Content-Type: application/json' -d '{"title":"Buy milk"}'
curl -i http://localhost:8000/tasks
curl -i -X PUT http://localhost:8000/tasks/4 -H 'Content-Type: application/json' -d '{"done":true}'
curl -i -X DELETE http://localhost:8000/tasks/4
curl -i http://localhost:8000/tasks/4
```

In the last three commands, replace `4` with the id returned by POST.
The following is an actual `curl -i` output, also saved in [the full log](docs/a1/curl-output.txt):

```http
HTTP/1.1 201 Created
date: Sat, 12 Dec 2026 09:36:36 GMT
server: uvicorn
content-length: 48
content-type: application/json

{"id":4,"title":"Task from curl","done":false}
```

Automated test of the real cycle with curl, with the server running:

```bash
.venv/bin/python scripts/check_curl.py
```

## Automated Tests

```bash
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
```

There are 31 test cases covering the CRUD cycle, HTTP status codes, errors, ids, strict validation, partial updates, no state changes on invalid data, and documentation. Each test case starts with its own in-memory list.

To repeat the browser test (development tools only):

```bash
.venv/bin/python -m pip install playwright==1.66.0
.venv/bin/python -m playwright install chromium
.venv/bin/python scripts/check_swagger.py
```

This script uses the **Try it out / Execute** controls to perform the operations; it requires the server to be running. It saves `docs/a1/swagger.png` again.

## Experiment: Restarting the Server

A fourth task was created, the process was stopped, and another was started: the new task disappeared and the three initial tasks returned. This happens because the list lives in the process's memory, which is freed upon shutdown; persistence would require a database or other storage, which is out of scope for this assignment.

This can be verified automatically with an isolated server on port 8001:

```bash
.venv/bin/python scripts/check_restart.py
```

## Files and Learning

| File | Purpose |
|---|---|
| `main.py` | Application, list, routes, HTTP responses, and error handling |
| `models.py` | Task structure and input rules with Pydantic |
| `run.sh` | Prepare and start with a single command |
| `requirements.txt` | Runtime dependencies |
| `requirements-dev.txt` | Additional testing dependencies |
| `tests/` | API contract tests |
| `scripts/` | Checks with curl, browser, and restart |
| `docs/` | Screenshots, logs, and verification records |
| `ai-version/` | Isolated comparison with other AI variants |


## Delivery Status

- Implemented and verified: server, root, health, CRUD, validation, Swagger, screenshot, README, and local commits by stage.
- The original assignment requires manual stages 0–6 and a student-written prompt. This build is assisted: it does not replace those authorship requirements.
- The personal reflection and the student's own prompt for stage 7 must be written by the student after understanding and reviewing the code.

## AI vs me — Assisted Comparison

The first variant is in `ai-version/a1-in-memory/initial.py`. The rematch is in `ai-version/a1-in-memory/main.py`; both remain separate from `main.py` and do not replace it.

With the same 31-test suite, the initial variant passed **1** and failed **30**; the corrected one passed **31 out of 31**. The logs are in [docs/a1/ai-initial-tests.txt](docs/a1/ai-initial-tests.txt) and [docs/a1/ai-rematch-tests.txt](docs/a1/ai-rematch-tests.txt).

| Verified Difference | Initial Variant | Main and Rematch |
|---|---|---|
| Missing title | 422 | 400 with JSON error |
| Empty or whitespace-only title | Accepts it | Rejects it with 400 |
| Unknown id | `detail` key | `error` key |
| `PUT {}` | Returns 200 with no changes | Returns 400 |
| `done: "false"` | Converts string to boolean | Rejects wrong type |
| Creating after deleting last id | Reuses id | Uses an incremental counter |
| Documentation | No descriptions, default 422 | Descriptions and actual status codes |

**What turned out better or simpler in the brief variant:** it puts everything in a single file and uses `next(...)` to locate a task without writing an explicit loop. The main version separates models and routes to make learning easier; the rematch keeps that `next` lookup and adds the validations. Fewer lines do not guarantee that rules are met, as the tests show.

**What it ignored or got wrong regarding the first prompt:** the prompt asked for only a title, so silently accepting an extra `done` field does not help catch client errors. It also assumed updating a task could modify nothing and that `null` could replace its values: these are decisions incompatible with the concrete contract we later verified.

**What the first prompt forgot to specify:** the exact 400 code, the `error` key, empty titles, strict types, extra fields, and non-reusable ids. The variant chose FastAPI/Pydantic defaults and calculated `max(id)+1`.

**Rematch:** the second prompt made those rules explicit, and the corrected variant passed the same 31 tests without modifying the main application.

## References

- [FastAPI First Steps](https://fastapi.tiangolo.com/tutorial/first-steps/)
- [Handling Errors and Validation](https://fastapi.tiangolo.com/tutorial/handling-errors/)
- [Metadata and Docs](https://fastapi.tiangolo.com/tutorial/metadata/)

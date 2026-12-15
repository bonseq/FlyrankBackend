# Assignment 1 — prompts

## First full specification used in this demonstration

Build in Python with FastAPI a simple API for an in-memory to-do list. Each task has id, title, and done. Start with three examples. I need GET / with the name Task API, version 1.0, and endpoints ["/tasks"], GET /health with status ok, GET /tasks, GET /tasks/{task_id}, POST /tasks, PUT /tasks/{task_id}, and DELETE /tasks/{task_id}. Creating requires title and returns 201 with done false. PUT modifies title and/or done. DELETE returns 204. If the id does not exist, respond 404 with a message. Include Swagger. Prioritize a short single-file version, without a database or writing tasks to disk.

Resulting file: `initial.py`.

## Full improved prompt used for the rematch

Build a self-contained API in Python with FastAPI for tasks stored in an in-memory list, without a database or file persistence. Three initial tasks with integer id, string title, and boolean done. GET / returns exactly {"name":"Task API","version":"1.0","endpoints":["/tasks"]}; GET /health returns {"status":"ok"}. Implement GET /tasks and GET /tasks/{task_id} with 200, POST /tasks with 201, PUT /tasks/{task_id} with 200, and DELETE /tasks/{task_id} with 204 and zero bytes of body. The new id must be incremental and not reused when deleting the last task. POST only receives title and creates done false. PUT accepts title, done, or both; preserve omitted fields. The title must be a strict string, with no leading/trailing spaces and non-empty; done must accept only strict JSON booleans. Reject null, empty body, malformed JSON, and unknown fields. All invalid requests, including non-integer ids, respond 400 with {"error":"message"}. A non-existent id with valid input returns 404 with {"error":"Task N not found"}. Validate before mutating the list. Add Swagger at /docs, a description for each endpoint, and input, output, and error schemas. Document the actual status codes; do not leave the 422 that FastAPI adds by default. Deliver a single file independent of the main application and maintain the same public contract so the same test suite can be run against both versions.

Resulting file: `main.py`.

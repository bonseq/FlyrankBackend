# Assignment 1 — local verification record

Checks run on 12 December 2026 (evidence regenerated in English on 15 December 2026):

| Check | Result |
|---|---|
| Main API: pytest | 31 cases passed |
| Initial AI variant: same tests | 1 passed, 30 failed; defects kept on purpose for comparison |
| AI rematch: same tests | 31 cases passed |
| Main API: curl against a real Uvicorn | Full CRUD; correct 200, 201, 204, 400 and 404 |
| Rematch: same curl cycle, port 8002 | Passed |
| Swagger in Chromium | Create, list, update and delete using Try it out / Execute |
| Swagger screenshot | Saved and visually inspected |
| Real server restart | 4 tasks before, 3 initial tasks after |
| Install in a fresh virtual environment | Dependencies installed and restart check passed |
| Start command `bash run.sh` | Server started on 127.0.0.1:8000 |
| `run.sh` syntax | `bash -n run.sh` without errors |

Logs: `curl-output.txt`, `ai-curl-output.txt`, `ai-initial-tests.txt`,
`ai-rematch-tests.txt`. The screenshot is `swagger.png`.

The in-memory tests import a fresh application per case so they do not
contaminate each other. The real HTTP checks use Uvicorn, curl and Chromium.

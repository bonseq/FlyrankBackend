# Assignment 2 (Week 3) — local verification record

Checks run on 15 December 2026 (Python 3.12.3, Linux):

| Check | Result |
|---|---|
| Main API: `pytest` (all suites) | 49 passed (31 A1 contract unchanged + 11 SQLite persistence + 7 extras/index) |
| Real server restarts (`scripts/check_restart.py`) | 4 sequential Uvicorn processes sharing one `tasks.db`: seed once, POST 201, PUT 200, DELETE 204, GET 404 all survived restarts |
| Real `curl -i` cycle (`scripts/check_curl.py`) | Passed against live Uvicorn (`docs/curl-output.txt`) |
| SQL by hand (`scripts/sql_by_hand.py`) | Ran all 5 Stage 4 SQL queries directly on `tasks.db` and verified live `GET /tasks` updates without restart (`docs/sql-by-hand.txt`) |
| Clean start (`rm -f tasks.db` + start server) | `tasks.db` created automatically with `tasks` table, indexes, and 3 seeded tasks |
| Query plan index check (`EXPLAIN QUERY PLAN`) | Confirmed `idx_tasks_done` is used for `WHERE done = 1` |
| AI initial SQLite variant (`ai-version/a2-sqlite/initial.py`) | 10 passed, 31 failed on the 41 HTTP contract + persistence tests (`docs/ai-initial-tests.txt`) |
| AI rematch SQLite variant (`ai-version/a2-sqlite/main.py`) | 41 passed, 0 failed (`docs/ai-rematch-tests.txt`); `check_curl.py` passed on port 8002 (`docs/ai-curl-output.txt`) |
| `run.sh` syntax | `bash -n run.sh` without errors |

## Pending manual steps before submission

- Open `tasks.db` in **DB Browser for SQLite**, capture a screenshot of the `tasks` table, and save it as `docs/db-browser.png` (and add the image link to `README.md` if desired).
- Push local commits to GitHub (`git push origin main`).

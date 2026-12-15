# Assignment 3 (Containerize your stack) — verification record

Checks run on 15 December 2026 (Docker 29.10.0, Docker Compose v5.8.0, PostgreSQL 16 Alpine, Redis 7 Alpine, Python 3.12.3):

| Check | Result |
|---|---|
| `pytest` (all suites against `tasks_test` in Postgres) | 51 passed (31 A1 contract **unchanged** + 11 Postgres persistence + 9 extras/health/index) |
| Repository swap proof (Stages 0–5) | `git diff` on `main.py`, `models.py`, and `tests/test_contract.py` was 0 lines across Stages 0–3 |
| Full-stack persistence (`scripts/check_restart.py`) | POST, PUT, DELETE, and 404 all survived 3 full `docker compose down` + `up` cycles |
| Live `curl -i` cycle (`scripts/check_curl.py`) | Passed against containerized API on `http://127.0.0.1:8000` (`docs/curl-output.txt`) |
| Direct `psql` inspection | `\dt` + `SELECT * FROM tasks` confirmed persisted rows (`docs/psql-output.txt`) |
| Health checks (`GET /health` & `GET /health/ready`) | `{"status":"ok"}` and `{"status":"ok","db":"ok","redis":"ok"}` (returns `503` if DB unreachable) |
| `EXPLAIN ANALYZE` index benchmark (`scripts/benchmark_index.py`) | 50,000 rows: `1.517 ms` Seq Scan -> `0.243 ms` Index Scan (`docs/explain-analyze.txt`) |
| Multi-stage `Dockerfile` image size | `233 MB` (single-stage) -> `214 MB` (multi-stage, non-root `appuser`, with `redis` added) |
| No-volume mortality experiment | Disposable Postgres without `-v` lost table/rows after `docker rm -f` |
| Secrets hygiene | `.env` is git-ignored; `git log --all -- .env` returned 0 commits |
| AI initial Postgres variant (`ai-version/a3-postgres/initial/`) | 13 passed, 28 failed (`docs/ai-initial-tests.txt`); missing volume & hardcoded password in compose |
| AI rematch Postgres variant (`ai-version/a3-postgres/rematch/`) | 41 passed, 0 failed (`docs/ai-rematch-tests.txt`) |

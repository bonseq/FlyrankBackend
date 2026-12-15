# Assignment 1 — AI vs me (in-memory version)

Kept for reference. The Assignment 2 (SQLite) comparison is in the main README.

The first variant is in [`initial.py`](initial.py). The rematch is in [`main.py`](main.py); both remain separate from the root `main.py` and do not replace it.

With the same 31-test suite, the initial variant passed **1** and failed **30**; the corrected one passed **31 out of 31**. The logs are in [docs/a1/ai-initial-tests.txt](../../docs/a1/ai-initial-tests.txt) and [docs/a1/ai-rematch-tests.txt](../../docs/a1/ai-rematch-tests.txt).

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

The full prompts are in [PROMPTS.md](PROMPTS.md).

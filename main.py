import logging
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.utils import get_openapi
from starlette.exceptions import HTTPException as StarletteHTTPException

import database as db
from models import Error, Task, TaskCreate, TaskStats, TaskUpdate

app = FastAPI(
    title="Task API", version="1.0",
    description="To-do task API. Tasks are stored in a containerized PostgreSQL database and survive restarts.",
    responses={400: {"model": Error}, 404: {"model": Error}},
)


def custom_openapi():
    """Document 400 instead of the 422 that FastAPI adds by default."""
    if app.openapi_schema is None:
        schema = get_openapi(title=app.title, version=app.version,
                             description=app.description, routes=app.routes)
        for path in schema["paths"].values():
            for operation in path.values():
                operation.get("responses", {}).pop("422", None)
        app.openapi_schema = schema
    return app.openapi_schema


app.openapi = custom_openapi

logger = logging.getLogger("task_api")

# Create the tasks table and seed three example tasks if missing, then PING Redis once if configured.
db.init_db()
try:
    redis_status = db.ping_redis()
    if redis_status == "ok":
        logger.info("Startup Redis PING: PONG")
except Exception as exc:  # pragma: no cover - startup connectivity guard
    logger.warning("Startup Redis PING failed: %s", exc)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    error = exc.errors()[0]
    location = ".".join(str(part) for part in error["loc"])
    return JSONResponse({"error": f"{location}: {error['msg']}"}, status_code=400)


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    return JSONResponse({"error": str(exc.detail)}, status_code=exc.status_code)


def not_found(task_id: int) -> HTTPException:
    return HTTPException(status_code=404, detail=f"Task {task_id} not found")


@app.get("/", summary="API information", description="Returns the name, the version and the main resource.")
async def root():
    return {"name": "Task API", "version": "1.0", "endpoints": ["/tasks"]}


@app.get("/health", summary="Server and database health", description="Checks that the server is up and PostgreSQL answers SELECT 1.")
def health():
    try:
        if not db.ping_db():
            raise HTTPException(status_code=503, detail="Database health check failed")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=503, detail="Database unreachable")
    return {"status": "ok"}


@app.get(
    "/health/ready",
    summary="Detailed readiness check",
    description="Runs SELECT 1 against PostgreSQL and PING against Redis (when configured).",
)
def health_ready():
    try:
        db_ok = db.ping_db()
    except Exception:
        raise HTTPException(status_code=503, detail="Database unreachable")
    if not db_ok:
        raise HTTPException(status_code=503, detail="Database health check failed")

    try:
        redis_status = db.ping_redis()
    except Exception:
        raise HTTPException(status_code=503, detail="Redis unreachable")

    return {"status": "ok", "db": "ok", "redis": redis_status}


@app.get(
    "/tasks",
    response_model=list[Task],
    summary="List tasks",
    description="Returns tasks from PostgreSQL. Supports optional search, done filter, and alphabetical sorting.",
)
def list_tasks(
    search: str | None = Query(default=None, description="Case-insensitive substring match on task title."),
    done: bool | None = Query(default=None, description="Filter by completion status (true or false)."),
    sort: Literal["id", "title"] = Query(default="id", description="Sort order: 'id' (default) or 'title' (alphabetical)."),
):
    return db.list_tasks(search=search, done=done, sort=sort)


@app.get(
    "/stats",
    response_model=TaskStats,
    summary="Task statistics",
    description="Returns total, completed and pending task counts computed in SQL with COUNT(*).",
)
def get_stats():
    return db.get_stats()


@app.get("/tasks/{task_id}", response_model=Task, summary="Get one task", description="Looks up a task by id; returns 404 if it does not exist.")
def get_task(task_id: int):
    task = db.get_task(task_id)
    if task is None:
        raise not_found(task_id)
    return task


@app.post("/tasks", status_code=201, response_model=Task, summary="Create a task", description="Assigns a new id and done=false. The title must be a non-empty string.")
def create_task(body: TaskCreate):
    return db.create_task(body.title)


@app.put("/tasks/{task_id}", response_model=Task, summary="Update a task", description="Updates title and/or done. Omitted fields keep their value. An empty body returns 400.")
def update_task(task_id: int, body: TaskUpdate):
    task = db.update_task(task_id, body.model_dump(exclude_unset=True))
    if task is None:
        raise not_found(task_id)
    return task


@app.delete("/tasks/{task_id}", status_code=204, summary="Delete a task", description="Deletes by id and returns 204 with no body; 404 if it does not exist.")
def delete_task(task_id: int):
    if not db.delete_task(task_id):
        raise not_found(task_id)
    return Response(status_code=204)

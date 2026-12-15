"""Rematch AI-generated SQLite migration (quarantined in ai-version/a2-sqlite/).

Built from the improved prompt. Start from the repo root with:
    .venv/bin/python -m uvicorn main:app --app-dir ai-version/a2-sqlite --port 8002
"""
from contextlib import asynccontextmanager, contextmanager
import os
from pathlib import Path
import sqlite3

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator
from starlette.exceptions import HTTPException as StarletteHTTPException

SEED_TASKS = [
    ("Study Python", False),
    ("Build my first API", False),
    ("Read the assignment", True),
]


def db_path() -> Path:
    return Path(os.environ.get("TASKS_DB_PATH", "tasks.db"))


@contextmanager
def connect():
    conn = sqlite3.connect(db_path(), isolation_level=None)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def transaction(conn: sqlite3.Connection):
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    conn.execute("COMMIT")


def init_db() -> None:
    with connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id    INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT    NOT NULL,
                done  INTEGER NOT NULL DEFAULT 0 CHECK (done IN (0, 1))
            )
            """
        )
        with transaction(conn):
            (count,) = conn.execute("SELECT COUNT(*) FROM tasks").fetchone()
            if count == 0:
                conn.executemany(
                    "INSERT INTO tasks (title, done) VALUES (?, ?)",
                    [(title, int(done)) for title, done in SEED_TASKS],
                )


def to_task(row: sqlite3.Row) -> dict:
    return {"id": row["id"], "title": row["title"], "done": bool(row["done"])}


class Task(BaseModel):
    id: int
    title: str
    done: bool


class Error(BaseModel):
    error: str


class TaskCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(strict=True, min_length=1, examples=["Buy milk"])


class TaskUpdate(TaskCreate):
    title: str | None = Field(default=None, strict=True, min_length=1)
    done: bool | None = Field(default=None, strict=True)

    @model_validator(mode="after")
    def validate_changes(self):
        if not self.model_fields_set:
            raise ValueError("Send title and/or done")
        for field in self.model_fields_set:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Task API",
    version="1.0",
    description="Self-contained SQLite Task API built from the rematch prompt.",
    responses={400: {"model": Error}, 404: {"model": Error}},
    lifespan=lifespan,
)


def custom_openapi():
    if app.openapi_schema is None:
        schema = get_openapi(
            title=app.title,
            version=app.version,
            description=app.description,
            routes=app.routes,
        )
        for path in schema["paths"].values():
            for operation in path.values():
                operation.get("responses", {}).pop("422", None)
        app.openapi_schema = schema
    return app.openapi_schema


app.openapi = custom_openapi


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


@app.get("/", description="Returns API metadata.")
def root():
    return {"name": "Task API", "version": "1.0", "endpoints": ["/tasks"]}


@app.get("/health", description="Checks server health.")
def health():
    return {"status": "ok"}


@app.get("/tasks", response_model=list[Task], description="Lists every task from SQLite.")
def list_tasks():
    with connect() as conn:
        rows = conn.execute("SELECT id, title, done FROM tasks ORDER BY id").fetchall()
    return [to_task(row) for row in rows]


@app.get("/tasks/{task_id}", response_model=Task, description="Gets one task by id or returns 404.")
def get_task(task_id: int):
    with connect() as conn:
        row = conn.execute(
            "SELECT id, title, done FROM tasks WHERE id = ?", (task_id,)
        ).fetchone()
    if row is None:
        raise not_found(task_id)
    return to_task(row)


@app.post("/tasks", status_code=201, response_model=Task, description="Inserts a new task into SQLite.")
def create_task(body: TaskCreate):
    with connect() as conn:
        cursor = conn.execute(
            "INSERT INTO tasks (title, done) VALUES (?, ?)", (body.title, 0)
        )
    return {"id": cursor.lastrowid, "title": body.title, "done": False}


@app.put("/tasks/{task_id}", response_model=Task, description="Updates title and/or done in a transaction.")
def update_task(task_id: int, body: TaskUpdate):
    changes = body.model_dump(exclude_unset=True)
    with connect() as conn, transaction(conn):
        row = conn.execute(
            "SELECT id, title, done FROM tasks WHERE id = ?", (task_id,)
        ).fetchone()
        if row is None:
            raise not_found(task_id)
        task = {**to_task(row), **changes}
        conn.execute(
            "UPDATE tasks SET title = ?, done = ? WHERE id = ?",
            (task["title"], int(task["done"]), task_id),
        )
    return task


@app.delete("/tasks/{task_id}", status_code=204, description="Deletes a task by id or returns 404.")
def delete_task(task_id: int):
    with connect() as conn:
        cursor = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    if cursor.rowcount == 0:
        raise not_found(task_id)
    return Response(status_code=204)

"""Rematch AI-generated Postgres migration (quarantined in ai-version/a3-postgres/rematch/).

Built from the improved prompt; passes the exact 41-test contract + Postgres persistence suite.
"""
from contextlib import asynccontextmanager
import os

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse
import psycopg
from psycopg.rows import dict_row
from pydantic import BaseModel, ConfigDict, Field, model_validator
from starlette.exceptions import HTTPException as StarletteHTTPException

SEED_TASKS = [
    ("Study Python", False),
    ("Build my first API", False),
    ("Read the assignment", True),
]


def get_conn():
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)


def init_db() -> None:
    with get_conn() as conn:
        with conn.transaction():
            conn.execute("SELECT pg_advisory_xact_lock(%s)", (424202,))
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id    SERIAL  PRIMARY KEY,
                    title TEXT    NOT NULL,
                    done  BOOLEAN NOT NULL DEFAULT FALSE
                )
                """
            )
            count = conn.execute("SELECT COUNT(*) AS c FROM tasks").fetchone()["c"]
            if count == 0:
                with conn.cursor() as cur:
                    cur.executemany("INSERT INTO tasks (title, done) VALUES (%s, %s)", SEED_TASKS)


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
    description="Self-contained Postgres Task API built from the rematch prompt.",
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


@app.get("/health", description="Checks server and database health.")
def health():
    with get_conn() as conn:
        row = conn.execute("SELECT 1 AS ok").fetchone()
    if not row or row["ok"] != 1:
        raise HTTPException(status_code=503, detail="Database health check failed")
    return {"status": "ok"}


@app.get("/tasks", response_model=list[Task], description="Lists every task from Postgres.")
def list_tasks():
    with get_conn() as conn:
        return conn.execute("SELECT id, title, done FROM tasks ORDER BY id").fetchall()


@app.get("/tasks/{task_id}", response_model=Task, description="Reads one task or returns 404.")
def get_task(task_id: int):
    with get_conn() as conn:
        row = conn.execute("SELECT id, title, done FROM tasks WHERE id = %s", (task_id,)).fetchone()
    if row is None:
        raise not_found(task_id)
    return row


@app.post("/tasks", status_code=201, response_model=Task, description="Inserts a new task into Postgres.")
def create_task(body: TaskCreate):
    with get_conn() as conn:
        row = conn.execute(
            "INSERT INTO tasks (title, done) VALUES (%s, %s) RETURNING id, title, done",
            (body.title, False),
        ).fetchone()
    return row


@app.put("/tasks/{task_id}", response_model=Task, description="Updates title and/or done atomically.")
def update_task(task_id: int, body: TaskUpdate):
    changes = body.model_dump(exclude_unset=True)
    with get_conn() as conn:
        with conn.transaction():
            row = conn.execute(
                "SELECT id, title, done FROM tasks WHERE id = %s FOR UPDATE", (task_id,)
            ).fetchone()
            if row is None:
                raise not_found(task_id)
            task = {**row, **changes}
            updated = conn.execute(
                "UPDATE tasks SET title = %s, done = %s WHERE id = %s RETURNING id, title, done",
                (task["title"], task["done"], task_id),
            ).fetchone()
    return updated


@app.delete("/tasks/{task_id}", status_code=204, description="Deletes a task by id or returns 404.")
def delete_task(task_id: int):
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM tasks WHERE id = %s", (task_id,))
    if cur.rowcount == 0:
        raise not_found(task_id)
    return Response(status_code=204)

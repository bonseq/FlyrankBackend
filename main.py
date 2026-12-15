from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.utils import get_openapi
from starlette.exceptions import HTTPException as StarletteHTTPException

import database as db
from models import Error, Task, TaskCreate, TaskUpdate

app = FastAPI(
    title="Task API", version="1.0",
    description="To-do task API. Data is kept in memory and is lost on restart.",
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

# Create tasks.db, the tasks table and the three example tasks if they are missing.
db.init_db()

tasks = [
    {"id": 1, "title": "Study Python", "done": False},
    {"id": 2, "title": "Build my first API", "done": False},
    {"id": 3, "title": "Read the assignment", "done": True},
]
next_id = 4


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


def find_task(task_id: int):
    for task in tasks:
        if task["id"] == task_id:
            return task
    raise not_found(task_id)


@app.get("/", summary="API information", description="Returns the name, the version and the main resource.")
async def root():
    return {"name": "Task API", "version": "1.0", "endpoints": ["/tasks"]}


@app.get("/health", summary="Server status", description="Checks that the server is up.")
async def health():
    return {"status": "ok"}


@app.get("/tasks", response_model=list[Task], summary="List tasks", description="Returns the tasks stored in the SQLite database.")
def list_tasks():
    return db.list_tasks()


@app.get("/tasks/{task_id}", response_model=Task, summary="Get one task", description="Looks up a task by id; returns 404 if it does not exist.")
def get_task(task_id: int):
    task = db.get_task(task_id)
    if task is None:
        raise not_found(task_id)
    return task


@app.post("/tasks", status_code=201, response_model=Task, summary="Create a task", description="Assigns a new id and done=false. The title must be a non-empty string.")
async def create_task(body: TaskCreate):
    global next_id
    task = {"id": next_id, "title": body.title, "done": False}
    next_id += 1
    tasks.append(task)
    return task


@app.put("/tasks/{task_id}", response_model=Task, summary="Update a task", description="Updates title and/or done. Omitted fields keep their value. An empty body returns 400.")
async def update_task(task_id: int, body: TaskUpdate):
    task = find_task(task_id)
    task.update(body.model_dump(exclude_unset=True))
    return task


@app.delete("/tasks/{task_id}", status_code=204, summary="Delete a task", description="Deletes by id and returns 204 with no body; 404 if it does not exist.")
async def delete_task(task_id: int):
    tasks.remove(find_task(task_id))
    return Response(status_code=204)

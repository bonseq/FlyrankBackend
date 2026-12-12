from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from models import TaskCreate, TaskUpdate

app = FastAPI(title="Task API", version="1.0")

tasks = [
    {"id": 1, "title": "Estudiar Python", "done": False},
    {"id": 2, "title": "Crear mi primera API", "done": False},
    {"id": 3, "title": "Leer la consigna", "done": True},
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


def find_task(task_id: int):
    for task in tasks:
        if task["id"] == task_id:
            return task
    raise HTTPException(status_code=404, detail=f"Task {task_id} not found")


@app.get("/")
async def root():
    return {"name": "Task API", "version": "1.0", "endpoints": ["/tasks"]}


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/tasks")
async def list_tasks():
    return tasks


@app.get("/tasks/{task_id}")
async def get_task(task_id: int):
    return find_task(task_id)


@app.post("/tasks", status_code=201)
async def create_task(body: TaskCreate):
    global next_id
    task = {"id": next_id, "title": body.title, "done": False}
    next_id += 1
    tasks.append(task)
    return task


@app.put("/tasks/{task_id}")
async def update_task(task_id: int, body: TaskUpdate):
    task = find_task(task_id)
    task.update(body.model_dump(exclude_unset=True))
    return task


@app.delete("/tasks/{task_id}", status_code=204)
async def delete_task(task_id: int):
    tasks.remove(find_task(task_id))
    return Response(status_code=204)

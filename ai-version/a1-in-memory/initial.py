"""First AI-generated variant: its mistakes are kept on purpose for comparison."""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Task API", version="1.0")
tasks = [
    {"id": 1, "title": "Study Python", "done": False},
    {"id": 2, "title": "Build my first API", "done": False},
    {"id": 3, "title": "Read the assignment", "done": True},
]


class NewTask(BaseModel):
    title: str


class Changes(BaseModel):
    title: str | None = None
    done: bool | None = None


def find(task_id):
    task = next((t for t in tasks if t["id"] == task_id), None)
    if task is None:
        raise HTTPException(404, f"Task {task_id} not found")
    return task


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
    return find(task_id)


@app.post("/tasks", status_code=201)
async def create_task(body: NewTask):
    task = {"id": max((t["id"] for t in tasks), default=0) + 1,
            "title": body.title, "done": False}
    tasks.append(task)
    return task


@app.put("/tasks/{task_id}")
async def update_task(task_id: int, body: Changes):
    task = find(task_id)
    task.update(body.model_dump(exclude_unset=True))
    return task


@app.delete("/tasks/{task_id}", status_code=204)
async def delete_task(task_id: int):
    tasks.remove(find(task_id))

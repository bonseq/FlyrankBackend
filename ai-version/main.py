"""Revancha de IA autocontenida. Arrancar desde la raíz con --app-dir ai-version."""
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator
from starlette.exceptions import HTTPException as StarletteHTTPException


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=1, strict=True)


class Patch(Input):
    title: str | None = Field(None, min_length=1, strict=True)
    done: bool | None = Field(None, strict=True)

    @model_validator(mode="after")
    def check(self):
        changes = self.model_dump(exclude_unset=True)
        if not changes or any(v is None for v in changes.values()):
            raise ValueError("Send non-null title and/or done")
        return self


class Task(BaseModel):
    id: int
    title: str
    done: bool


class Error(BaseModel):
    error: str


app = FastAPI(title="Task API", version="1.0", responses={400: {"model": Error}, 404: {"model": Error}})
tasks = [
    {"id": 1, "title": "Estudiar Python", "done": False},
    {"id": 2, "title": "Crear mi primera API", "done": False},
    {"id": 3, "title": "Leer la consigna", "done": True},
]
counter = 4


@app.exception_handler(RequestValidationError)
async def invalid(request: Request, exc: RequestValidationError):
    return JSONResponse({"error": str(exc.errors()[0]["msg"])}, status_code=400)


@app.exception_handler(StarletteHTTPException)
async def missing(request: Request, exc: StarletteHTTPException):
    return JSONResponse({"error": str(exc.detail)}, status_code=exc.status_code)


def find(task_id):
    task = next((t for t in tasks if t["id"] == task_id), None)
    if task is None:
        raise HTTPException(404, f"Task {task_id} not found")
    return task


@app.get("/", description="Describe la API.")
async def root():
    return {"name": "Task API", "version": "1.0", "endpoints": ["/tasks"]}


@app.get("/health", description="Comprueba el estado del servidor.")
async def health():
    return {"status": "ok"}


@app.get("/tasks", response_model=list[Task], description="Lista todas las tareas en memoria.")
async def listing():
    return tasks


@app.get("/tasks/{task_id}", response_model=Task, description="Consulta una tarea o devuelve 404.")
async def reading(task_id: int):
    return find(task_id)


@app.post("/tasks", status_code=201, response_model=Task, description="Crea con título obligatorio e id creciente.")
async def creating(body: Input):
    global counter
    task = {"id": counter, "title": body.title, "done": False}
    counter += 1
    tasks.append(task)
    return task


@app.put("/tasks/{task_id}", response_model=Task, description="Modifica title y/o done; valida tipos y cuerpo vacío.")
async def updating(task_id: int, body: Patch):
    task = find(task_id)
    task.update(body.model_dump(exclude_unset=True))
    return task


@app.delete("/tasks/{task_id}", status_code=204, description="Borra una tarea sin devolver contenido.")
async def deleting(task_id: int):
    tasks.remove(find(task_id))
    return Response(status_code=204)


def schema():
    if app.openapi_schema is None:
        spec = get_openapi(title=app.title, version=app.version, routes=app.routes)
        for path in spec["paths"].values():
            for operation in path.values():
                operation["responses"].pop("422", None)
        app.openapi_schema = spec
    return app.openapi_schema


app.openapi = schema

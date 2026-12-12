from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.utils import get_openapi
from starlette.exceptions import HTTPException as StarletteHTTPException

from models import Error, Task, TaskCreate, TaskUpdate

app = FastAPI(
    title="Task API", version="1.0",
    description="API de tareas pendientes. Los datos se guardan en memoria y se pierden al reiniciar.",
    responses={400: {"model": Error}, 404: {"model": Error}},
)


def custom_openapi():
    """Documentar 400 en lugar del 422 que FastAPI añade por defecto."""
    if app.openapi_schema is None:
        schema = get_openapi(title=app.title, version=app.version,
                             description=app.description, routes=app.routes)
        for path in schema["paths"].values():
            for operation in path.values():
                operation.get("responses", {}).pop("422", None)
        app.openapi_schema = schema
    return app.openapi_schema


app.openapi = custom_openapi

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


@app.get("/", summary="Información de la API", description="Devuelve el nombre, la versión y el recurso principal.")
async def root():
    return {"name": "Task API", "version": "1.0", "endpoints": ["/tasks"]}


@app.get("/health", summary="Estado del servidor", description="Comprueba que el servidor está encendido.")
async def health():
    return {"status": "ok"}


@app.get("/tasks", response_model=list[Task], summary="Listar tareas", description="Devuelve las tareas guardadas en memoria.")
async def list_tasks():
    return tasks


@app.get("/tasks/{task_id}", response_model=Task, summary="Consultar una tarea", description="Busca por id; devuelve 404 si no existe.")
async def get_task(task_id: int):
    return find_task(task_id)


@app.post("/tasks", status_code=201, response_model=Task, summary="Crear una tarea", description="Asigna un id nuevo y done=false. El título debe ser texto no vacío.")
async def create_task(body: TaskCreate):
    global next_id
    task = {"id": next_id, "title": body.title, "done": False}
    next_id += 1
    tasks.append(task)
    return task


@app.put("/tasks/{task_id}", response_model=Task, summary="Modificar una tarea", description="Actualiza title y/o done. Los campos omitidos mantienen su valor. Un cuerpo vacío devuelve 400.")
async def update_task(task_id: int, body: TaskUpdate):
    task = find_task(task_id)
    task.update(body.model_dump(exclude_unset=True))
    return task


@app.delete("/tasks/{task_id}", status_code=204, summary="Eliminar una tarea", description="Elimina por id y devuelve 204 sin cuerpo; si no existe, 404.")
async def delete_task(task_id: int):
    tasks.remove(find_task(task_id))
    return Response(status_code=204)

# Task API — TP de Backend

API de lista de tareas construida con Python y FastAPI. Permite crear, consultar,
modificar y eliminar tareas (CRUD). Guarda una lista **solamente en memoria**:
no utiliza base de datos ni escribe las tareas en archivos.

**Autoría:** implementación y documentación generadas con asistencia de Codex por
pedido del estudiante. Los commits registran las etapas reales de esta construcción
asistida; no representan trabajo manual independiente del estudiante.
El repositorio es local. No se creó ningún repositorio remoto ni se publicó código.

## Instalar y arrancar

Requisitos: Python 3.12 o superior con `venv` y `pip`, y conexión a internet para
descargar dependencias. En Ubuntu, si faltan: `sudo apt install python3-venv python3-pip`.

Desde la carpeta de este repositorio, ejecutar **un comando** en Linux/macOS:

```bash
bash run.sh
```

El script crea `.venv` si no existe, instala las dependencias y arranca Uvicorn en
`http://127.0.0.1:8000` (localhost). Dejar esa terminal abierta; `Ctrl+C` lo detiene.
La primera ejecución tarda más porque descarga las dependencias.

También se puede preparar el entorno manualmente:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

En Windows: crear el entorno con `py -m venv .venv`, instalar con
`.venv\Scripts\python -m pip install -r requirements.txt` y arrancar con
`.venv\Scripts\python -m uvicorn main:app --port 8000`.

## Endpoints

| Método | Ruta | Función | Éxito | Errores |
|---|---|---|---|---|
| GET | `/` | Nombre, versión y recurso principal | 200 | — |
| GET | `/health` | Estado del servidor | 200 | — |
| GET | `/tasks` | Todas las tareas | 200 | — |
| GET | `/tasks/{task_id}` | Una tarea por id | 200 | 400 id inválido; 404 inexistente |
| POST | `/tasks` | Crear con `title` | 201 | 400 cuerpo inválido |
| PUT | `/tasks/{task_id}` | Modificar `title` y/o `done` | 200 | 400 datos inválidos; 404 inexistente |
| DELETE | `/tasks/{task_id}` | Borrar | 204, sin cuerpo | 400 id inválido; 404 inexistente |

Documentación interactiva: [Swagger UI](http://localhost:8000/docs).
Especificación generada: [OpenAPI JSON](http://localhost:8000/openapi.json).

### Reglas de validación

- `POST` requiere `{"title": "Comprar leche"}`. Asigna un id creciente y `done: false`.
- `title` debe ser texto y no puede quedar vacío después de quitar espacios de los extremos.
- `PUT` acepta `title`, `done` o ambos. Los campos omitidos conservan su valor.
  Esto sigue el comportamiento solicitado en el TP para PUT.
- En PUT se permite `{"done": true}` sin enviar título; si se envía título debe ser válido.
- `done` solo acepta los booleanos JSON `true` y `false`, no `"true"`, `"false"`, 0 ni 1.
- No se aceptan `null`, cuerpos vacíos, JSON mal formado ni campos desconocidos.
- Los ids los asigna el servidor y no pueden modificarse. No se reutilizan durante la ejecución.
- Datos inválidos: `400` y `{"error": "explicación"}`. Id desconocido: `404`
  y, por ejemplo, `{"error": "Task 99 not found"}`.
- Si el cuerpo y el id son inválidos a la vez, primero se valida el cuerpo: puede devolver 400.

## Probar en Swagger

1. Abrir `/docs`, desplegar `POST /tasks` y pulsar **Try it out**.
2. Enviar `{"title": "Estudiar backend"}` con **Execute**. Debe responder 201.
3. Anotar el `id` devuelto; ejecutar `GET /tasks` y comprobar que aparece.
4. En `PUT /tasks/{task_id}`, ingresar ese id y enviar `{"done": true}`. Debe responder 200.
5. En `DELETE /tasks/{task_id}`, ingresar ese id y ejecutar. Debe responder 204 sin cuerpo.
6. Consultar ese id con GET: debe responder 404.

Captura real, tomada después de probar el ciclo desde los botones de Swagger:

![Swagger UI con todos los endpoints y una respuesta 201 real](docs/swagger.png)

Swagger descarga sus recursos visuales desde una CDN; el navegador necesita conexión
para cargarlos. La API local puede funcionar sin conexión una vez instaladas sus dependencias.

## Probar con curl

Con el servidor encendido, usar otra terminal:

```bash
curl -i http://localhost:8000/health
curl -i -X POST http://localhost:8000/tasks -H 'Content-Type: application/json' -d '{"title":"Comprar leche"}'
curl -i http://localhost:8000/tasks
curl -i -X PUT http://localhost:8000/tasks/4 -H 'Content-Type: application/json' -d '{"done":true}'
curl -i -X DELETE http://localhost:8000/tasks/4
curl -i http://localhost:8000/tasks/4
```

En los tres últimos comandos reemplazar `4` por el id que devolvió POST.
La siguiente es una salida real de `curl -i`, conservada también en
[el registro completo](docs/curl-output.txt):

```http
HTTP/1.1 201 Created
date: Sat, 12 Dec 2026 09:36:36 GMT
server: uvicorn
content-length: 48
content-type: application/json

{"id":4,"title":"Tarea desde curl","done":false}
```

Prueba automática del ciclo real con curl, con servidor encendido:

```bash
.venv/bin/python scripts/check_curl.py
```

## Pruebas automáticas

```bash
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
```

Hay 31 casos que cubren el ciclo CRUD, códigos HTTP, errores, ids, validación estricta,
actualizaciones parciales, ausencia de cambios ante datos inválidos y documentación.
Cada caso empieza con su propia lista en memoria.

Para repetir la prueba del navegador (solo herramientas de desarrollo):

```bash
.venv/bin/python -m pip install playwright==1.66.0
.venv/bin/python -m playwright install chromium
.venv/bin/python scripts/check_swagger.py
```

Este script usa los controles **Try it out / Execute** para realizar las operaciones;
requiere el servidor encendido. Guarda de nuevo `docs/swagger.png`.

## Experimento: reiniciar el servidor

Se creó una cuarta tarea, se apagó el proceso y se arrancó otro: la tarea nueva
desapareció y regresaron las tres tareas iniciales. Esto sucede porque la lista vive
en la memoria del proceso, que se libera al apagarlo; la persistencia requeriría
una base de datos u otro almacenamiento, fuera del alcance de este TP.

Se puede comprobar automáticamente con un servidor aislado en el puerto 8001:

```bash
.venv/bin/python scripts/check_restart.py
```

## Archivos y aprendizaje

| Archivo | Para qué sirve |
|---|---|
| `main.py` | Aplicación, lista, rutas, respuestas HTTP y manejo de errores |
| `models.py` | Estructura de tareas y reglas de entrada con Pydantic |
| `run.sh` | Preparar y arrancar con un comando |
| `requirements.txt` | Dependencias para ejecutar |
| `requirements-dev.txt` | Dependencias adicionales para pruebas |
| `tests/` | Pruebas del contrato de la API |
| `scripts/` | Comprobaciones con curl, navegador y reinicio |
| `docs/` | Captura, registros y guía de aprendizaje |
| `ai-version/` | Comparación aislada con otras variantes de IA |

Leer [la guía paso a paso](docs/GUIA.md) para entender el código y practicar cómo explicarlo.

## Estado de entrega

- Implementados y comprobados: servidor, raíz, health, CRUD, validación, Swagger,
  captura, README y commits locales por etapas.
- Publicación en GitHub pendiente por instrucción explícita del usuario. No hay remoto configurado.
- La consigna original exige etapas 0–6 manuales y un prompt escrito por el estudiante.
  Esta construcción es asistida: no sustituye esos requisitos de autoría.
- La reflexión personal y el prompt propio de la etapa 7 deben ser escritos por el
  estudiante después de comprender y revisar el código.

## AI vs me — comparación asistida

Esta es una comparación **ilustrativa entre implementaciones generadas por IA**.
La versión principal también fue construida por Codex; no corresponde afirmar que
el estudiante escribió manualmente una de ellas. Los prompts fueron redactados por
Codex y están completos en [ai-version/PROMPTS.md](ai-version/PROMPTS.md).
El estudiante debe añadir su propio prompt y reflexión para completar la parte
personal que exige la consigna.

La primera variante está en `ai-version/initial.py`. La revancha está en
`ai-version/main.py`; ambas quedan separadas de `main.py` y no lo reemplazan.

Con la misma batería de 31 pruebas, la variante inicial pasó **1** y falló **30**;
la corregida pasó **31 de 31**. Los registros están en
[docs/ai-initial-tests.txt](docs/ai-initial-tests.txt) y
[docs/ai-rematch-tests.txt](docs/ai-rematch-tests.txt).

| Diferencia comprobada | Variante inicial | Principal y revancha |
|---|---|---|
| Título ausente | 422 | 400 con error JSON |
| Título vacío o solo espacios | Lo acepta | Lo rechaza con 400 |
| Id desconocido | Clave `detail` | Clave `error` |
| `PUT {}` | Devuelve 200 sin cambios | Devuelve 400 |
| `done: "false"` | Convierte texto a booleano | Rechaza el tipo incorrecto |
| Crear después de borrar el último id | Reutiliza el id | Usa un contador creciente |
| Documentación | Sin descripciones, con 422 por defecto | Descripciones y códigos reales |

**Qué resultó mejor o más simple en la variante breve:** reúne todo en un archivo
y usa `next(...)` para localizar una tarea sin escribir un bucle explícito. La
principal separa modelos y rutas para facilitar el aprendizaje; la revancha mantiene
esa búsqueda con `next` y añade las validaciones. Menos líneas no garantizan que
se cumplan las reglas, como muestran las pruebas.

**Qué ignoró o hizo mal respecto del primer prompt:** el prompt pedía solamente
un título, por lo que aceptar `done` adicional silenciosamente no ayuda a detectar
errores del cliente. También interpretó que modificar una tarea podía no modificar
nada y que `null` podía reemplazar sus valores: son decisiones incompatibles con
el contrato concreto que después verificamos.

**Qué olvidó especificar el primer prompt:** el 400 exacto, la clave `error`,
los títulos vacíos, los tipos estrictos, los campos extra y los ids no reutilizables.
La variante eligió los valores de FastAPI/Pydantic y calcular `max(id)+1`.

**Revancha:** el segundo prompt hizo explícitas esas reglas y la variante corregida
pasó las mismas 31 pruebas sin modificar la aplicación principal.

Para repetir las comprobaciones desde la raíz:

```bash
TASK_API_MODULE=ai-version/initial.py .venv/bin/python -m pytest -q
TASK_API_MODULE=ai-version/main.py .venv/bin/python -m pytest -q
git diff --no-index main.py ai-version/main.py
```

El primer comando falla deliberadamente porque conserva la variante defectuosa.
`git diff --no-index` devuelve código 1 cuando encuentra diferencias; eso es normal.

Para arrancar la revancha sin interferir con el servidor principal:

```bash
.venv/bin/python -m uvicorn main:app --app-dir ai-version --port 8002
```

Abrir `http://localhost:8002/docs`. El diff está guardado en
[docs/ai-diff.patch](docs/ai-diff.patch).

La revancha también pasó el ciclo real con curl en el puerto 8002;
la salida está en [docs/ai-curl-output.txt](docs/ai-curl-output.txt).

## Referencias

- [Primeros pasos de FastAPI](https://fastapi.tiangolo.com/tutorial/first-steps/)
- [Manejo de errores y validación](https://fastapi.tiangolo.com/tutorial/handling-errors/)
- [Metadatos y documentación](https://fastapi.tiangolo.com/tutorial/metadata/)

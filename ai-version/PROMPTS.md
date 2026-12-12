# Prompts de la comparación ilustrativa

Ambos prompts fueron redactados por Codex para esta demostración, no por el
estudiante. La primera variante se generó deliberadamente con una especificación
breve; la segunda, después de revisar los resultados de las pruebas.

## Primera especificación completa usada en esta demostración

Construí en Python con FastAPI una API sencilla para una lista de tareas en memoria.
Cada tarea tiene id, title y done. Empezá con tres ejemplos. Necesito GET / con el
nombre Task API, versión 1.0 y endpoints ["/tasks"], GET /health con status ok, GET
/tasks, GET /tasks/{task_id}, POST /tasks, PUT /tasks/{task_id} y DELETE /tasks/{task_id}.
Crear requiere title y devuelve 201 con done false. PUT modifica title y/o done.
DELETE devuelve 204. Si el id no existe, responder 404 con un mensaje. Incluí Swagger.
Priorizá una versión breve en un solo archivo, sin base de datos ni escritura de tareas a disco.

Archivo resultante: `initial.py`.

## Prompt mejorado completo usado para la revancha

Construí una API autocontenida en Python con FastAPI para tareas guardadas en una
lista en memoria, sin base de datos ni persistencia en archivos. Tres tareas iniciales
con id entero, title de texto y done booleano. GET / devuelve exactamente
{"name":"Task API","version":"1.0","endpoints":["/tasks"]}; GET /health devuelve
{"status":"ok"}. Implementá GET /tasks y GET /tasks/{task_id} con 200, POST /tasks
con 201, PUT /tasks/{task_id} con 200 y DELETE /tasks/{task_id} con 204 y cero bytes de cuerpo.
El id nuevo debe ser creciente y no reutilizarse al borrar la última tarea. POST
solo recibe title y crea done false. PUT acepta title, done o ambos; conservar los
campos omitidos. El título debe ser texto estricto, sin espacios en los extremos y
no vacío; done debe aceptar únicamente booleanos JSON estrictos. Rechazar null,
cuerpo vacío, JSON mal formado y campos desconocidos. Todos los pedidos inválidos,
incluyendo ids no enteros, responden 400 con {"error":"mensaje"}. Un id inexistente
con entrada válida devuelve 404 con {"error":"Task N not found"}. Validar antes de
mutar la lista. Agregar Swagger en /docs, descripción para cada endpoint y esquemas
de entrada, salida y errores. Documentar los códigos reales; no dejar el 422 que
FastAPI añade por defecto. Entregar un solo archivo independiente de la aplicación
principal y mantener el mismo contrato público para poder ejecutar la misma batería
de pruebas sobre ambas versiones.

Archivo resultante: `main.py`.

# Entender tu API desde cero

## 1. Qué construimos

Una lista de tareas a la que otros programas pueden enviar pedidos. Una tarea es
un conjunto de datos: `{"id": 1, "title": "Estudiar Python", "done": false}`.
El id identifica, el título describe y done indica si está terminada.

La API no tiene una pantalla de recordatorios para usuarios finales. Tiene rutas
que reciben pedidos y devuelven datos. Swagger es una pantalla para explorar y
probar esas rutas.

## 2. Las herramientas

- **Python** es el lenguaje en el que escribimos el programa.
- **FastAPI** nos permite definir qué hacer cuando llega un pedido a cada ruta.
- **Uvicorn** es el servidor que escucha los pedidos y los entrega a FastAPI.
- **Pydantic** comprueba que los datos tengan los campos y tipos correctos.
- **pip** descarga bibliotecas. `requirements.txt` indica cuáles instalar.
- **.venv** separa las herramientas de este proyecto de las de otros proyectos.
- **Git** conserva versiones locales. **GitHub** es un servicio donde podés publicarlas.

## 3. Seguir un pedido de principio a fin

Cuando creás una tarea desde Swagger ocurre esto:

1. El navegador envía `POST /tasks` con un cuerpo JSON, por ejemplo `{"title":"Comprar pan"}`.
2. Uvicorn recibe el pedido y FastAPI encuentra la función `create_task`.
3. Antes de ejecutarla, Pydantic revisa el cuerpo con las reglas de `TaskCreate`.
4. La función usa `next_id`, crea el diccionario, aumenta el contador y agrega la tarea a `tasks`.
5. FastAPI devuelve la tarea como JSON y el código `201 Created`.

Si el título falta, la función no llega a ejecutarse: el manejador de validación
devuelve `400` con un mensaje en `error`. Esto evita guardar tareas inválidas.

## 4. Leer main.py

`from fastapi import FastAPI` importa una herramienta de una biblioteca.
`app = FastAPI(...)` crea nuestra aplicación.

`tasks = [...]` crea una lista de Python. Cada elemento `{...}` es un diccionario:
asocia nombres como `title` con sus valores. Los tres diccionarios iniciales
permiten probar la API sin tener que crear tareas primero.

`@app.get("/tasks")` relaciona un tipo de pedido (`GET`) y una ruta (`/tasks`)
con la función que aparece debajo. Esa combinación se llama endpoint.

`async def list_tasks():` define una función preparada para ejecutarse en un
servidor asíncrono. Para entender el TP alcanza con seguir las instrucciones
de su cuerpo: `return tasks` devuelve la lista.

En `/tasks/{task_id}`, la parte entre llaves cambia. Para `/tasks/2`, FastAPI
entrega el número `2` a la función. `task_id: int` exige que sea un entero.

`find_task` recorre la lista y devuelve la tarea con el id buscado. Si no la
encuentra, lanza `HTTPException` con 404. `http_error` convierte ese error al
formato pedido por la consigna: `{"error":"Task 99 not found"}`.

`create_task` usa un contador que empieza en 4. Aumentarlo después de asignar
el id evita reutilizar ids al borrar la última tarea. `global next_id` permite
actualizar el contador que está definido fuera de la función.

`update_task` usa `exclude_unset=True` para tomar solo los campos enviados.
Por eso `{"done":true}` cambia done y conserva el título. No reemplaza el
título con un valor vacío por haberlo omitido.

`delete_task` busca y quita la tarea. Devuelve `Response(status_code=204)`:
una respuesta sin cuerpo. No devuelve `{}` ni `null`.

## 5. Leer models.py

`Task` describe una tarea completa: id entero, título de texto y done booleano.
Se usa para documentar y verificar las respuestas.

`TaskCreate` describe la entrada de POST. El título es obligatorio;
`min_length=1` impide texto vacío y `str_strip_whitespace=True` quita espacios
de los extremos. `strict=True` impide aceptar números como títulos.

`TaskUpdate` permite omitir title o done, pero su validador exige al menos un
cambio. `model_fields_set` indica los campos que el cliente realmente envió.
Así distinguimos omitir title de enviar explícitamente `"title": null`.

`extra="forbid"` rechaza campos no previstos: por ejemplo, el cliente no puede
elegir su propio id. `done` es estricto para que `"false"`, que es texto,
no se confunda con `false`, que es un booleano JSON.

## 6. Códigos de respuesta

| Código | Qué significa aquí |
|---|---|
| 200 | Se consultó o modificó correctamente |
| 201 | Se creó una tarea |
| 204 | Se borró correctamente; no hay cuerpo |
| 400 | El pedido tiene datos inválidos |
| 404 | La tarea no existe |

FastAPI normalmente responde 422 ante ciertos datos inválidos. El TP pide 400;
por eso personalizamos `validation_error` y ajustamos OpenAPI para que Swagger
documente lo que la API realmente responde.

## 7. Por qué se pierden los datos

`tasks` es una variable del proceso. Al detenerlo, su memoria desaparece.
Cuando lo volvés a ejecutar, Python vuelve a crear la lista con sus tres ejemplos.
Los archivos de código y los commits permanecen, pero no conservan las tareas nuevas.

Por ese mismo motivo hay que ejecutar este ejercicio con **un solo proceso**.
Varios workers tendrían listas separadas. El TP no requiere una base de datos.

## 8. Cómo practicar y explicarlo

Arrancá con `bash run.sh` y abrí `http://localhost:8000/docs`.

1. Creá una tarea con tu nombre y anotá el id. Explicá por qué la respuesta es 201.
2. Consultala por id y comparala con lo que aparece en la lista.
3. Marcala terminada con `{"done":true}` y observá que el título sigue igual.
4. Intentá crear otra con `{"title":"   "}`. Explicá por qué no se guarda.
5. Borrá la primera y volvé a consultarla. Diferenciá 204 de 404.
6. Creá otra, reiniciá el servidor y explicá por qué desaparece.
7. Buscá en el código la función responsable de cada respuesta.

Una explicación posible del diseño, después de entenderlo:

> La API maneja tareas con FastAPI. Guarda una lista en memoria y valida las
> entradas con Pydantic. Cada ruta responde con el código HTTP correspondiente.
> Swagger permite probarla y las pruebas verifican los casos correctos y los errores.

No hace falta memorizar el código: necesitás poder seguir qué recibe, qué cambia
y qué devuelve cada función.

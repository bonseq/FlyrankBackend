# Verificación de entrega local

Comprobaciones ejecutadas el 12 de diciembre de 2026:

| Comprobación | Resultado |
|---|---|
| API principal: pytest | 31 casos aprobados |
| Variante inicial de IA: mismas pruebas | 1 aprobado, 30 fallidos; defectos preservados para comparar |
| Revancha de IA: mismas pruebas | 31 casos aprobados |
| API principal: curl contra Uvicorn real | CRUD completo; 200, 201, 204, 400 y 404 correctos |
| Revancha: mismo ciclo con curl, puerto 8002 | Aprobado |
| Swagger en Chromium | Crear, listar, modificar y eliminar usando Try it out/Execute |
| Captura de Swagger | Guardada e inspeccionada visualmente |
| Reinicio real de servidor | 4 tareas antes, 3 iniciales después |
| Instalación en un entorno virtual nuevo | Dependencias instaladas y prueba de reinicio aprobada |
| Comando de arranque `bash run.sh` | Servidor iniciado en 127.0.0.1:8000 |
| Sintaxis de run.sh | `bash -n run.sh` sin errores |
| GitHub | Sin publicación ni remoto, por indicación del usuario |

Registros: `curl-output.txt`, `ai-curl-output.txt`, `ai-initial-tests.txt`,
`ai-rematch-tests.txt`. La captura es `swagger.png`.

Las pruebas en memoria importan una aplicación nueva por caso para que no se
contaminen entre sí. Las pruebas HTTP reales usan Uvicorn, curl y Chromium.

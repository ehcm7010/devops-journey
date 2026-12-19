# 2026-12-19 - Práctica de Python (pasos 1 a 5)

## Qué se hizo

1. Guía de scripts (docs/Guia-Scripts.md): explicación línea por línea de los scripts Bash, la app FastAPI, los tests, Docker, CI y Terraform.
2. Ejercicios de Python en practica/ (commit 8ee46bc), cada uno con una predicción y un cambio propio:
   - 01_basicos.py: variables, listas, diccionarios, funciones, for e if.
   - 02_entorno.py: os.getenv, lectura y escritura de archivos, sys.exit y códigos de salida.
   - 03_errores.py: try/except, raise ValueError y pruebas de límites.
   - 04_http.py: entorno virtual, httpx 0.27.2 y comprobación de servicios con códigos 200, 404 y ConnectError.
   - 05_json.py: json.loads sobre una respuesta con formato de Prometheus y alerta por umbral de tasa de errores.
3. practica/requirements.txt con httpx==0.27.2. El entorno virtual practica/.venv y practica/estado.txt están en .gitignore.

## Versiones

- Python 3.12.3 (sistema) y httpx 0.27.2 (la misma de devops-demo-app).

## Costo

Cero. No se creó el laboratorio.

## Lecciones

- Un script que termina sin salida y con código 0 suele ser un archivo no guardado o vacío: comprobar con wc -l y head.
- Un error de red (ConnectError) no es lo mismo que una respuesta HTTP de error (404): se tratan por separado.
- Un código de salida distinto de 0 es lo que el CI usa para detectar un fallo.
- Un formato mal elegido engaña: {UMBRAL:.0%} mostró 0% para un umbral de 0,5 %. Usar {UMBRAL:.1%}.
- Probar los límites (por ejemplo 49151) encuentra más errores que probar valores típicos.
- Prometheus entrega los valores como texto: convertir con float().

## Estado

Sin laboratorio, costo en cero. Pasos 6 (pytest para scripts propios) y 7 (endpoint GET /items/{id} en FastAPI) pendientes.

## Siguiente

Día 13: Terraform contra AWS real en una sesión corta, con destroy el mismo día.
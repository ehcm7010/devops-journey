# 2026-12-20 - Práctica de Python (pasos 6 y 7)

## Qué se hizo

1. Paso 6, tests con pytest (devops-journey, commit 0de63d9): practica/puertos.py con leer_puerto y leer_puertos extraídas de 03_errores.py, y practica/test_puertos.py con 8 tests (valores válidos, límites 1 y 49151, texto no numérico, fuera de rango con pytest.raises y match, parametrize y mezcla de entradas). Se rompió la función a propósito cambiando > por >= y el test de límites lo detectó. pytest==8.3.3 añadido a practica/requirements.txt.
2. Paso 7, endpoint GET /items/{id} (devops-demo-app, commit f6d147a): el test se escribió primero y falló los 3 casos; después se añadió el endpoint con consulta parametrizada, HTTPException 404 con el mensaje "Item no encontrado" y validación del entero (422). Nuevo tests/test_item_by_id.py. 9 tests en verde.
3. CI en verde (test, build y update-infra); el bot añadió en devops-demo-infra el commit 5474d5f con el digest nuevo.

## Versiones

- Python 3.12.3, pytest 8.3.3, httpx 0.27.2, FastAPI 0.168.3 (sin cambios).

## Costo

Cero. PostgreSQL local con docker compose up -d db y docker compose down al terminar. Sin clúster ni recursos en AWS.

## Lecciones

- La terminal conservaba el entorno virtual de otra app: comprobar siempre con which python.
- Un test debe fallar antes de escribir el código. Sin endpoint, FastAPI ya responde 404 "Not Found": comprobar también el mensaje evita que el test pase por la razón equivocada.
- Los bordes exactos (1 y 49151) detectan errores de un carácter, como > frente a >=.
- Una función que devuelve datos, en lugar de imprimir, es fácil de probar.
- Un id mayor que 2147483647 daría error de PostgreSQL y 500, no 404. Pendiente: Path(ge=1, le=2147483647).
- Pendiente: probar httpx2 en los tests (aviso de Starlette).
- Tras un push en devops-demo-app, hacer git pull --rebase en devops-demo-infra por el commit del bot.

## Estado

Base de datos local apagada, sin contenedores, costo en cero.

## Siguiente

Día 14: alertas basadas en logs con el ruler de Loki (ver PLAN.md).

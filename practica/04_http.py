# Ejercicio 4: comprobar si un servicio responde, con httpx.
import os
import sys

import httpx

# URL por defecto; se puede cambiar con la variable LAB_URL.
#url = os.getenv("LAB_URL", "http://localhost:8000/health")
urls = [
    "http://localhost:8000/health",
    "http://localhost:8000/README.md",
    "http://localhost:8000/no-existe",
]

def comprobar(url):
    """Devuelve True si la URL responde con código 200."""
    try:
        respuesta = httpx.get(url, timeout=3.0)
    except httpx.RequestError as e:
        print(f"FALLO: no se pudo conectar a {url} ({type(e).__name__})")
        return False

    if respuesta.status_code == 200:
        print(f"OK: {url} respondió 200 en {respuesta.elapsed.total_seconds():.3f}s")
        return True

    print(f"FALLO: {url} respondió {respuesta.status_code}")
    return False


#if comprobar(url):
#    sys.exit(0)
#sys.exit(1)
resultados = [comprobar(u) for u in urls]
fallos = resultados.count(False)
print(f"Resumen: {len(urls) - fallos} OK, {fallos} fallos")
sys.exit(1 if fallos else 0)
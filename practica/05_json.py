# Ejercicio 5: leer JSON con el formato de una respuesta de Prometheus.
import json
import sys

# Texto JSON de ejemplo, como lo devuelve Prometheus a una consulta instantánea.
respuesta_texto = """
{
  "status": "success",
  "data": {
    "resultType": "vector",
    "result": [
      {"metric": {"handler": "/items", "status": "2xx"}, "value": [1766142000, "120"]},
      {"metric": {"handler": "/items", "status": "5xx"}, "value": [1766142000, "3"]},
      {"metric": {"handler": "/health", "status": "2xx"}, "value": [1766142000, "300"]}
    ]
  }
}
"""

# json.loads convierte texto JSON en diccionarios y listas de Python.
datos = json.loads(respuesta_texto)

if datos["status"] != "success":
    print("La consulta falló")
    sys.exit(1)

resultados = datos["data"]["result"]
print(f"Series recibidas: {len(resultados)}")

total = 0.0
errores = 0.0
for serie in resultados:
    etiquetas = serie["metric"]
    valor = float(serie["value"][1])  # Prometheus entrega el valor como texto
    print(f"{etiquetas['handler']} {etiquetas['status']} -> {valor}")
    total += valor
    if etiquetas["status"] == "5xx":
        errores += valor

tasa = errores / total
print(f"Peticiones: {total:.0f}, errores 5xx: {errores:.0f}, tasa: {tasa:.2%}")

UMBRAL = 0.005  # 1 %
if tasa > UMBRAL:
    print(f"ALERTA: la tasa supera {UMBRAL:.1%}")
    sys.exit(1)

print("Dentro del umbral")
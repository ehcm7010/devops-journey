# Ejercicio 2: variables de entorno, archivos y códigos de salida.
import os
import sys

# os.getenv lee una variable de entorno; si no existe, devuelve el valor por defecto.
laboratorio = os.getenv("LAB_NOMBRE", "demo")
archivo_salida = os.getenv("LAB_ARCHIVO", "practica/estado.txt")

servicios = {"app": 8000, "postgres": 5432, "grafana": 3000}

# "w" abre el archivo para escribir (lo crea o lo reemplaza).
# with cierra el archivo solo al terminar el bloque.
with open(archivo_salida, "w") as f:
    f.write(f"laboratorio={laboratorio}\n")
    for nombre, puerto in servicios.items():
        f.write(f"{nombre}={puerto}\n")

print(f"Escrito {archivo_salida}")

# Leer el archivo de vuelta, línea por línea.
total = 0
with open(archivo_salida) as f:
    for linea in f:
        print("leído:", linea.strip())
        total += 1

# Código de salida: 0 significa éxito, distinto de 0 significa fallo.
if total != len(servicios) + 1:
    print("El archivo no tiene las líneas esperadas")
    sys.exit(1)

print("Todo correcto")
sys.exit(0)
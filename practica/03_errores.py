# Ejercicio 3: manejo de errores con try/except y códigos de salida.
import sys


def leer_puerto(texto):
    """Convierte texto a puerto válido (1 a 65535) o lanza ValueError."""
    puerto = int(texto)  # lanza ValueError si no es un número
    if puerto < 1 or puerto > 65535:
        raise ValueError(f"puerto fuera de rango: {puerto}")
    return puerto


entradas = ["8000", "5432", "abc", "49151", "3000", "0", "-5"]
validos = []
errores = 0

for entrada in entradas:
    try:
        validos.append(leer_puerto(entrada))
    except ValueError as e:
        print(f"ERROR con '{entrada}': {e}")
        errores += 1

print(f"Válidos: {validos}")
print(f"Errores: {errores}")

if errores > 0:
    sys.exit(1)
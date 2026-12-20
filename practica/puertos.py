# Funciones reutilizables para trabajar con puertos de red.

PUERTO_MINIMO = 1
PUERTO_MAXIMO = 49151


def leer_puerto(texto):
    """Convierte texto a un puerto válido o lanza ValueError."""
    puerto = int(texto)  # lanza ValueError si no es un número
    if puerto < PUERTO_MINIMO or puerto > PUERTO_MAXIMO:
        raise ValueError(f"puerto fuera de rango: {puerto}")
    return puerto


def leer_puertos(entradas):
    """Devuelve (válidos, errores) a partir de una lista de textos."""
    validos = []
    errores = []
    for entrada in entradas:
        try:
            validos.append(leer_puerto(entrada))
        except ValueError as e:
            errores.append(f"{entrada}: {e}")
    return validos, errores

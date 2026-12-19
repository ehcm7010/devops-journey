# Ejercicio 1: fundamentos de Python con datos del laboratorio.
# Los comentarios empiezan con # y Python los ignora.

# Variables: un nombre que guarda un valor.
laboratorio = "demo"          # texto (str)
nodos = 2                     # número entero (int)
activo = False                # verdadero o falso (bool)

# Diccionario: pares clave -> valor.
servicios = {
    "app": 8000,
    "postgres": 5432,
    "argocd": 8080,
    "grafana": 3000,
}

# Lista: colección ordenada de elementos.
herramientas = ["k3d", "kubectl", "helm", "terraform", "argocd"]


def describir(nombre, puerto):
    """Devuelve una frase con el nombre y el puerto de un servicio."""
    return f"{nombre} escucha en el puerto {puerto}"


print(f"Laboratorio: {laboratorio}, nodos: {nodos}, activo: {activo}")

# Bucle for sobre un diccionario: .items() da la clave y el valor.
for nombre, puerto in servicios.items():
    print(describir(nombre, puerto))

# Bucle for sobre una lista, con if para filtrar.
for herramienta in herramientas:
    if "l" in herramienta:
        print(f"{herramienta} contiene l")

print(f"Total de herramientas: {len(herramientas)}")


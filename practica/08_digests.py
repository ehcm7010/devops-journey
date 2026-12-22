from pathlib import Path
import re

REPO = Path.home() / "devops" / "devops-demo-infra"
AMBIENTES = ["dev", "staging", "prod"]


def leer_digest(ambiente):
    archivo = REPO / "kubernetes" / "overlays" / ambiente / "kustomization.yaml"
    texto = archivo.read_text()
    encontrado = re.search(r"sha256:[0-9a-f]{64}", texto)
    if encontrado is None:
        raise ValueError(f"No hay digest en {archivo}")
    return encontrado.group()


digests = {}
for ambiente in AMBIENTES:
    digests[ambiente] = leer_digest(ambiente)
    print(f"{ambiente:8} {digests[ambiente][:19]}")

if len(set(digests.values())) == 1:
    print("Los tres ambientes usan la misma imagen")
else:
    print("Hay diferencias: falta promover")
"""Comprueba que ningún ambiente tenga contraseñas en texto plano."""
import sys
from pathlib import Path

OVERLAYS = Path.home() / "devops/devops-demo-infra/kubernetes/overlays"

problemas = []
for ambiente in ["dev", "staging", "prod"]:
    carpeta = OVERLAYS / ambiente
    texto = (carpeta / "kustomization.yaml").read_text()
    if "secretGenerator" in texto:
        problemas.append(f"{ambiente}: usa secretGenerator")
    elif not (carpeta / "db-sealedsecret.yaml").exists():
        problemas.append(f"{ambiente}: falta db-sealedsecret.yaml")
    else:
        print(f"{ambiente}: correcto")

if problemas:
    print(problemas)
    sys.exit(1)
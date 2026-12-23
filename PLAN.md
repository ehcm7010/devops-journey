# Plan DevOps hasta mayo 2027

Documento consolidado a partir de la conversación original. Objetivo: obtener una plaza relacionada con DevOps/plataforma en el trabajo en mayo, con evidencia pública en GitHub.

Reglas del laboratorio:
- Linux Mint, paso a paso, comando por comando.
- Costo mínimo: todo se construye y se destruye el mismo día.
- Cada sesión termina con evidencia, commit en `devops-journey` y destrucción del laboratorio.
- Regla de oro con la IA: no aceptar código que no puedas explicar línea por línea.

## 1. Curso de 24 semanas

| Fase | Semanas | Tema | Entregable |
|---|---|---|---|
| 1 | 1-4 (dic-ene) | Linux, redes, Git, Bash/Python | Repo con scripts documentados |
| 2 | 5-8 (ene-feb) | Docker, Compose, Trivy, imágenes multi-stage | App dockerizada en un registry |
| 3 | 9-12 (feb-mar) | GitHub Actions, OIDC, SAST, secretos | Pipeline build-test-deploy |
| 4 | 13-16 (mar) | AWS (VPC, IAM, S3, RDS, EKS), Terraform, Ansible, Vault | Infra que se crea y destruye con un comando |
| 5 | 17-20 (abr) | Kubernetes, Helm, Kustomize, Argo CD | App en K8s gestionada por GitOps |
| 6 | 21-24 (may) | Prometheus, Grafana, Loki, OpenTelemetry, SLOs, Kyverno | Proyecto integrador completo |

Certificaciones sugeridas: AWS Solutions Architect Associate (o Cloud Practitioner) y Terraform Associate o CKA.

Estrategia para la plaza:
- Hablar con tu manager en enero, no en abril.
- Ofrecerte como apoyo al equipo de infraestructura/plataforma.
- Documentar cada proyecto con README claro.
- Preparar tres historias de incidentes o automatizaciones con métricas.
- Hacer simulacros de entrevista con IA.

Rutina semanal: 8-10 h en bloques de 90 min; un día de teoría, dos de laboratorio, uno de proyecto; viernes de repaso.

## 2. Proyecto integrador: plataforma interna

Una API (FastAPI + PostgreSQL) desplegada de forma repetible, segura y observable.

Arquitectura objetivo:
- Repo de aplicación: código, Dockerfile multi-stage, tests.
- Repo de infraestructura: Terraform (VPC, EKS, RDS, IAM), manifiestos de Kubernetes, Argo CD.
- GitHub Actions con OIDC hacia AWS, escaneo con Trivy y push de imagen.
- Kubernetes con Helm o Kustomize; Argo CD para GitOps.
- Prometheus, Grafana y Loki con dashboard y alerta de SLO.

Fases de 6 semanas:
1. Alcance, repos, app y Dockerfile, diagrama.
2. Terraform: red, clúster y base de datos; apply y destroy.
3. CI/CD con build, tests, Trivy y push.
4. Helm y Argo CD; un cambio en el repo se refleja sin intervención manual.
5. Observabilidad: métricas, dashboard, logs y alerta de SLO.
6. Romper cosas a propósito, runbook y demo.

Entregables: README, diagrama, SLOs en una página, runbook con tres incidentes y demo de 10 minutos.

SLOs propuestos: disponibilidad 99.5 % mensual, latencia p95 menor a 300 ms, tasa de error menor a 1 %.

## 3. Estrategia de costo casi cero

- Kubernetes local con k3d.
- AWS simulado con LocalStack para Terraform, S3, IAM y RDS.
- AWS real solo en sesiones cortas de validación, con `terraform destroy` el mismo día.
- GitHub Actions gratis en repos públicos.
- Si creas una cuenta AWS nueva, el plan gratuito dura 6 meses y los créditos caducan a los 12; usa LocalStack como entorno principal.

## 4. Repositorios

- `devops-journey`: registro diario en `logs/`.
- `devops-demo-app`: la aplicación.
- `devops-demo-infra`: Terraform, Kubernetes, Argo CD, observabilidad y docs.

Estructura de `devops-demo-infra`:

```
devops-demo-infra/
├── terraform/
│   ├── modules/{network,eks,database}/
│   └── environments/dev/{main.tf,variables.tf,outputs.tf,backend.tf}
├── kubernetes/
│   ├── base/{deployment.yaml,service.yaml,ingress.yaml,kustomization.yaml}
│   └── overlays/dev/kustomization.yaml
├── argocd/application.yaml
├── observability/{prometheus/values.yaml,grafana/dashboard.json,alerts/slo-rules.yaml}
├── docs/{architecture.md,runbook.md,slo.md}
└── README.md
```

## 5. Día 1: preparar Linux Mint (versión corregida)

Corrección importante: los comandos originales fijaban `noble` en el repo de Docker y usaban `lsb_release -cs` para HashiCorp. En Linux Mint, `lsb_release -cs` devuelve el nombre de Mint y no el de Ubuntu, y `noble` solo vale para Mint 22. Aquí se usa el código base de Ubuntu:

```bash
. /etc/os-release && echo "$UBUNTU_CODENAME"
```

### Bloque 1: instalar herramientas

```bash
UBU=$(. /etc/os-release && echo "$UBUNTU_CODENAME")

sudo apt update
sudo apt install -y ca-certificates curl gnupg wget

sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $UBU stable" | sudo tee /etc/apt/sources.list.d/docker.list
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

wget -O- https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $UBU main" | sudo tee /etc/apt/sources.list.d/hashicorp.list
sudo apt update && sudo apt install -y terraform

out=$(mktemp)
wget -nv -O$out https://cli.github.com/packages/githubcli-archive-keyring.gpg
sudo cp $out /etc/apt/keyrings/githubcli-archive-keyring.gpg
sudo chmod go+r /etc/apt/keyrings/githubcli-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" | sudo tee /etc/apt/sources.list.d/github-cli.list > /dev/null
sudo apt update && sudo apt install -y gh

curl -LO "https://dl.k8s.io/release/$(curl -Ls https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
sudo install -o root -g root -m 0755 kubectl /usr/local/bin/kubectl
curl -s https://raw.githubusercontent.com/k3d-io/k3d/main/install.sh | bash
```

### Bloque 2: permisos y verificación

```bash
sudo usermod -aG docker $USER
newgrp docker
docker --version
kubectl version --client
k3d version
terraform version
gh --version
```

### Bloque 3: GitHub y repo de registro

```bash
gh auth login          # GitHub.com, HTTPS, navegador
gh api user --jq .login
mkdir -p ~/devops && cd ~/devops
gh repo create devops-journey --public --add-readme --clone
cd devops-journey
mkdir -p logs
```

### Bloque 4: primera entrada

```bash
cat > logs/2026-12-11.md <<'LOG'
# 2026-12-11 — Día 1

## Instalado en Linux Mint
- Docker, kubectl, k3d, Terraform y GitHub CLI.

## Siguiente paso
- Crear el repositorio de la aplicación demo.
LOG
git add .
git commit -m "Día 1: entorno base instalado"
git push
```

## 6. Día 2: demo-app (FastAPI + PostgreSQL)

```bash
cd ~/devops
gh repo create devops-demo-app --public --clone
cd devops-demo-app
mkdir -p app tests .github/workflows
touch app/__init__.py
```

```bash
cat > requirements.txt <<'EOF'
fastapi==0.115.0
uvicorn[standard]==0.30.6
psycopg2-binary==2.9.9
pytest==8.3.3
httpx==0.27.2
EOF

cat > app/database.py <<'EOF'
import os
import psycopg2

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://demo:demo@localhost:5432/demo"
)

def get_conn():
    return psycopg2.connect(DATABASE_URL)

def init_db():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS items (
                    id SERIAL PRIMARY KEY,
                    name TEXT NOT NULL
                );
            """)
        conn.commit()
EOF

cat > app/models.py <<'EOF'
from pydantic import BaseModel

class ItemIn(BaseModel):
    name: str

class ItemOut(BaseModel):
    id: int
    name: str
EOF

cat > app/main.py <<'EOF'
from contextlib import asynccontextmanager
from fastapi import FastAPI
from .database import get_conn, init_db
from .models import ItemIn, ItemOut

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(title="DevOps Demo API", lifespan=lifespan)

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/items", response_model=list[ItemOut])
def list_items():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, name FROM items ORDER BY id;")
            rows = cur.fetchall()
    return [{"id": r[0], "name": r[1]} for r in rows]

@app.post("/items", response_model=ItemOut, status_code=201)
def create_item(item: ItemIn):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO items (name) VALUES (%s) RETURNING id, name;",
                (item.name,),
            )
            row = cur.fetchone()
        conn.commit()
    return {"id": row[0], "name": row[1]}
EOF

cat > Dockerfile <<'EOF'
FROM python:3.12-slim AS builder
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.12-slim
WORKDIR /app
COPY --from=builder /install /usr/local
COPY app ./app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
EOF

cat > docker-compose.yaml <<'EOF'
services:
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: demo
      POSTGRES_PASSWORD: demo
      POSTGRES_DB: demo
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U demo"]
      interval: 5s
      timeout: 3s
      retries: 5

  app:
    build: .
    environment:
      DATABASE_URL: postgresql://demo:demo@db:5432/demo
    ports:
      - "8000:8000"
    depends_on:
      db:
        condition: service_healthy
EOF

printf ".git\n.github\ntests\n__pycache__\n*.pyc\n.env\n" > .dockerignore
printf "__pycache__/\n*.pyc\n.env\n.venv/\n.pytest_cache/\n" > .gitignore

cat > tests/test_health.py <<'EOF'
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
EOF

cat > tests/test_items.py <<'EOF'
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_create_and_list_items():
    created = client.post("/items", json={"name": "teclado"})
    assert created.status_code == 201
    assert created.json()["name"] == "teclado"

    listed = client.get("/items")
    assert listed.status_code == 200
    assert any(item["name"] == "teclado" for item in listed.json())
EOF

printf "# DevOps Demo App\n\nAPI en FastAPI con PostgreSQL, base del proyecto integrador.\n\n## Endpoints\n- GET /health\n- GET /items\n- POST /items\n\n## Ejecutar en local\n\n    docker compose up --build\n" > README.md
```

Probar y destruir (con espera, porque la app tarda unos segundos en aceptar conexiones):

```bash
docker compose up --build -d
for i in $(seq 1 30); do curl -sf http://localhost:8000/health && break; sleep 1; done; echo
curl -X POST http://localhost:8000/items -H "Content-Type: application/json" -d '{"name":"teclado"}'; echo
curl http://localhost:8000/items; echo
docker compose down -v
```

Si `/health` no responde, revisa `docker compose logs app --tail 30` antes de destruir.

Registrar el Día 2:

```bash
cd ~/devops/devops-journey
printf "# 2026-12-11 — Día 2\n\n- App FastAPI + PostgreSQL con Docker Compose.\n- Probados /health y /items. Laboratorio destruido con docker compose down -v.\n" > logs/2026-12-11-dia2.md
git add . && git commit -m "Día 2: demo-app local funcionando" && git push
```

Nota: la rama por defecto de tus repos es `master`, no `main`.

## 7. Día 3: pruebas locales y CI

```bash
cd ~/devops/devops-demo-app
sudo apt install -y python3-venv
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
docker compose up -d db
until docker compose exec -T db pg_isready -U demo; do sleep 1; done
pytest -v
docker compose down -v
deactivate
```

Workflow `.github/workflows/ci.yaml`:

```yaml
name: CI
on:
  push:
    branches: [master]
  pull_request:

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16-alpine
        env:
          POSTGRES_USER: demo
          POSTGRES_PASSWORD: demo
          POSTGRES_DB: demo
        ports:
          - 5432:5432
        options: >-
          --health-cmd "pg_isready -U demo"
          --health-interval 5s
          --health-timeout 3s
          --health-retries 5
    env:
      DATABASE_URL: postgresql://demo:demo@localhost:5432/demo
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install -r requirements.txt
      - run: pytest -v

  build:
    runs-on: ubuntu-latest
    needs: test
    steps:
      - uses: actions/checkout@v4
      - run: docker build -t devops-demo-app:ci .
      - uses: aquasecurity/trivy-action@0.28.0
        with:
          image-ref: devops-demo-app:ci
          severity: CRITICAL
          exit-code: "0"
```

Publicar y observar:

```bash
git add . && git commit -m "CI: tests con Postgres y build con Trivy" && git push
gh run watch
```

## 8. Día 4: clúster k3d local

```bash
k3d cluster create demo --agents 1 -p "8080:80@loadbalancer"
kubectl get nodes
docker build -t devops-demo-app:local .
k3d image import devops-demo-app:local -c demo
```

Al terminar el día:

```bash
k3d cluster delete demo
```


## 9. Progreso y siguientes pasos

Estado al día 15 (22 de diciembre de 2026): días 1 a 15 completados, más una práctica de Python (pasos 1 a 7). Sin recursos en AWS, laboratorio destruido, costo en cero.

| Día | Tema                                                       |
| --- | ---------------------------------------------------------- |
| 1   | Herramientas y repositorio de registro                     |
| 2   | Aplicación de prueba con Docker Compose                    |
| 3   | Tests con pytest y CI en GitHub Actions                    |
| 4   | Kubernetes con k3d                                         |
| 5   | initContainer, Secret y Kustomize                          |
| 6   | Repositorio de infraestructura, GHCR y CI endurecido       |
| 7   | Argo CD y GitOps                                           |
| 8   | El CI actualiza el digest de la imagen en infraestructura  |
| 9   | Argo CD fijado, Prometheus, Grafana y SLOs                 |
| 10  | Loki 7.7.0 y Alloy 1.16.1, logs en Grafana                 |
| 11  | Prueba desde cero, dashboard y alertas                     |
| 12  | App resistente, FastAPI 0.168.3 y Terraform con LocalStack |
| 13  | Cuenta de AWS, IAM limitado y Terraform contra AWS real    |
| 14  | Tres ambientes: dev, staging y prod con promoción por digest |
| 15  | Promoción por Pull Request con aprobación, SLOs en tres ambientes y securityContext |
| Extra | Práctica de Python, pasos 1 a 7 (practica/ y GET /items/{id}) |

Los diarios están en devops-journey/logs/ y el seguimiento en el tablero [https://github.com/users/ehcm7010/projects/1](https://github.com/users/ehcm7010/projects/1). La explicación de cada script está en docs/Guia-Scripts.md.


## 10. Agenda desde el día 16 (3 sesiones por semana)

Estimación hecha el 22 de diciembre de 2026: 34 sesiones de 3 a 4 horas, más 30 minutos de Python por sesión. Se ajusta según el ritmo real.

| Semana | Fechas | Días del curso | Temas |
|---|---|---|---|
| 1 | 28 dic - 3 ene | 16-18 | Sealed Secrets y Helm |
| 2 | 4 - 10 ene | 19-21 | Trivy bloqueante, ShellCheck, SAST, protección de main y hotfix |
| 3 | 11 - 17 ene | 22-24 | Dashboard de tres ambientes, alertas de logs y OpenTelemetry |
| 4 | 18 - 24 ene | 25-27 | Fin de observabilidad y Kyverno |
| 5 | 25 - 31 ene | 28-30 | Linux y redes con diagnóstico de fallos |
| 6 | 1 - 7 feb | 31-33 | GitHub OIDC y Terraform con módulos |
| 7 | 8 - 14 feb | 34-36 | Estado remoto, VPC, IAM y RDS |
| 8 | 15 - 21 feb | 37-39 | EKS y Ansible |
| 9 | 22 - 28 feb | 40-42 | Ansible y Vault |
| 10 | 1 - 7 mar | 43-45 | Proyecto integrador: diagrama, runbook y SLOs |
| 11 | 8 - 14 mar | 46-48 | Demo y simulacros de entrevista |
| 12 | 15 - 21 mar | 49 | Último simulacro y 2 sesiones de margen |

Abril y mayo: repaso y postulación. Hablar con el manager en enero. Las certificaciones no están incluidas en las horas. Antes de usar recursos de AWS con costo se revisa el precio y se decide.

### Entorno de trabajo desde el día 12

Desde el día 12 se trabaja en Visual Studio Code (Linux Mint) en lugar de solo la terminal bash:

- Los comandos se ejecutan igual, en la terminal integrada de VS Code (Ctrl+`), que sigue siendo bash. Las reglas no cambian: pwd antes de git, git status --short antes de git add, un bloque a la vez y versiones fijadas.
- Los archivos se crean o editan en el editor (se abren con code ruta/archivo) en lugar de heredocs con cat. El contenido de cada archivo se entrega en un bloque aparte, indicando la ruta.
- El control de versiones puede usar el panel Source Control para revisar diffs; el commit lleva siempre el trailer Co-authored-by: Perplexity <noreply@perplexity.ai>.
- Extensiones recomendadas con versión anotada en el diario: HashiCorp Terraform, Docker, YAML y GitHub Actions.
- Los documentos anteriores al día 12 describen el flujo solo con bash; los comandos siguen siendo válidos dentro de la terminal integrada.
- Antes de ejecutar Python, comprobar el entorno virtual con which python.
- Cada paso del curso se explica desde el punto de vista de un DevOps engineer (por qué, cómo se opera, qué se pregunta en entrevistas) y, cuando aplique, con una nota de DevSecOps (riesgo, mitigación y evidencia).

### Plan del día 12 (completado el 19 de diciembre de 2026)

1. App resistente a una base de datos vacía (devops-demo-app): run_with_schema crea la tabla items bajo demanda, con test.
2. FastAPI 0.168.3 con prometheus-fastapi-instrumentator 8.1.1, versiones fijadas, tests y CI en verde.
3. Terraform 1.16.1 con LocalStack 4.14.0 (última versión sin token): bucket S3 simulado, apply y destroy.

### Plan del día 13 (completado el 20 de diciembre de 2026)

1. Cuenta de AWS con plan Free, MFA en el usuario raíz y alerta de presupuesto de gasto cero.
2. Usuario IAM terraform-lab sin consola, con política limitada a buckets con prefijo devops-journey-eduardo-.
3. AWS CLI 2.44.5 con versión fija y perfil configurado sin mostrar la clave.
4. Terraform contra AWS real (devops-demo-infra/terraform/aws): bucket S3 con versionado y bloqueo de acceso público; plan, apply, comprobación con la CLI y destroy el mismo día. Clave desactivada al terminar.

### Práctica de Python (completada el 20 de diciembre de 2026)

Pasos 1 a 7: fundamentos, entorno y archivos, errores, httpx, JSON, tests con pytest y el endpoint GET /items/{id} con 404. Archivos en devops-journey/practica/ y en devops-demo-app.

### Plan del día 14 (completado el 21 de diciembre de 2026)

1. Tres ambientes (dev, staging y prod) con Kustomize: base común y un overlay por ambiente con namespace, contraseña de laboratorio, host de Ingress y réplicas propios.
2. ApplicationSet de Argo CD que genera una Application por ambiente.
3. NetworkPolicies (default-deny y permisos mínimos), LimitRange, ResourceQuota y Pod Security Admission (enforce baseline, warn restricted).
4. scripts/promote.sh: promoción por digest solo de dev a staging y de staging a prod.
5. Validación del id en GET /items/{id} (Path con ge=1 y le=2147483647) con tests primero.
6. Flujo completo comprobado: commit en la app, CI, digest en dev por el bot, promoción a staging y a prod, los tres ambientes con el mismo digest. Laboratorio destruido.

El ruler de Loki quedó pospuesto.

### Plan del día 15

1. Encender el laboratorio con lab-up.sh y lab-observability.sh.
2. Workflow de GitHub Actions para promover (workflow_dispatch que ejecuta promote.sh y abre un Pull Request).
3. Protección de la rama main y aprobación obligatoria para prod (Environments de GitHub), con simulacro de revisión.
4. Extender el ServiceMonitor y las reglas de SLO a staging y prod, que hoy solo cubren dev.
5. securityContext en la app y la base para cumplir el perfil restricted de Pod Security (comprobar antes el usuario del Dockerfile).
6. Cerrar con diario, resumen, guía de scripts y tarjeta; destruir el laboratorio con lab-down.sh.

### Después del día 15

- Dashboard de Grafana para los tres ambientes y protección de la rama main.
- Práctica diaria de Python al final de cada jornada, desde el paso 8.
- Sealed Secrets (gratuito, en el clúster) para reemplazar las contraseñas de laboratorio de los overlays.
- Chart de Helm con valores por ambiente (cambia el bot del CI, que hoy edita el digest del overlay dev con sed).
- Simulacro de hotfix, Trivy bloqueante en el CI, ShellCheck en el CI y alertas de logs con el ruler de Loki.

### Más adelante

- Pendientes menores: probar httpx2 en los tests; actualizar Terraform a la 1.17.3 en un día dedicado.
- Terraform contra AWS real con más recursos (por ejemplo una VPC) en sesiones cortas, con destroy el mismo día y aviso previo si hay costo.
- Afinar la política IAM de terraform-lab a las acciones mínimas de S3.


Avance al 23 de diciembre de 2026: el día 16 (Sealed Secrets) se completó antes de la fecha prevista. Helm queda para los días 17 y 18.

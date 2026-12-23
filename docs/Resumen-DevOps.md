# DevOps Journey: resumen de los días 1 a 15

Estado: Días 1 a 15 completados. Linux Mint, costo cero. Este documento reúne los comandos finales y correctos, sin los errores intermedios, para retomar el trabajo desde aquí.

## Estado actual

- Repos: `devops-journey` (main), `devops-demo-app` (master) y `devops-demo-infra` (main).
- Ambientes dev, staging y prod con Kustomize y ApplicationSet de Argo CD, en un clúster k3d que se destruye cada día.
- El CI publica la imagen y actualiza dev; la promoción a staging y prod se hace por Pull Request, con aprobación para prod.
- SLOs en los tres ambientes, pods sin root y Pod Security restricted.

## Día 1: herramientas y repo de registro

Primero identifica el código base de Ubuntu (en Mint no sirve `lsb_release -cs`):

```bash
. /etc/os-release && echo "$UBUNTU_CODENAME"
```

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

Permisos de Docker y verificación:

```bash
sudo usermod -aG docker $USER
newgrp docker
docker --version
kubectl version --client
k3d version
terraform version
gh --version
```

GitHub y repo de registro (el repo no existía; se crea con gh):

```bash
gh auth login
gh api user --jq .login
mkdir -p ~/devops && cd ~/devops
gh repo create devops-journey --public --add-readme --clone
cd devops-journey
mkdir -p logs
```

Alias útil y permanente:

```bash
echo "alias k=kubectl" >> ~/.bashrc
source ~/.bashrc
```

## Día 2: demo-app en Docker Compose

```bash
cd ~/devops
gh repo create devops-demo-app --public --clone
cd devops-demo-app
mkdir -p app tests .github/workflows
touch app/__init__.py
```

Archivos (ejecutar en bash; usan heredoc):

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

printf ".git\n.github\ntests\n__pycache__\n*.pyc\n.env\n.venv\n" > .dockerignore
printf "__pycache__/\n*.pyc\n.env\n.venv*/\n.pytest_cache/\nbin/\nlib/\nlib64\npyvenv.cfg\n" > .gitignore
```

Probar (con espera, porque la app tarda unos segundos en aceptar conexiones):

```bash
docker compose up --build -d
for i in $(seq 1 30); do curl -sf http://localhost:8000/health && break; sleep 1; done; echo
curl -X POST http://localhost:8000/items -H "Content-Type: application/json" -d '{"name":"teclado"}'; echo
curl http://localhost:8000/items; echo
docker compose down -v
```

## Día 3: tests locales y CI

Archivos de pytest y tests corregidos:

```bash
cat > pytest.ini <<'EOF'
[pytest]
pythonpath = .
testpaths = tests
EOF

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


def test_create_and_list_items():
    with TestClient(app) as client:
        created = client.post("/items", json={"name": "teclado"})
        assert created.status_code == 201
        assert created.json()["name"] == "teclado"

        listed = client.get("/items")
        assert listed.status_code == 200
        assert any(item["name"] == "teclado" for item in listed.json())
EOF
```

Ejecutar tests en local (el entorno se llama `.venv`):

```bash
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

Workflow de CI (`.github/workflows/ci.yaml`):

```bash
cat > .github/workflows/ci.yaml <<'EOF'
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
      - uses: aquasecurity/trivy-action@v0.36.0
        with:
          image-ref: devops-demo-app:ci
          severity: CRITICAL
          exit-code: "0"
EOF
```

Publicar y observar:

```bash
git status --short
git add .
git commit -m "Configurar pytest y CI"
git push
gh run watch
gh run view --log-failed
```

## Día 4: k3d y despliegue

```bash
k3d cluster create demo --agents 1 -p "8080:80@loadbalancer"
kubectl get nodes
cd ~/devops/devops-demo-app
docker build -t devops-demo-app:local .
k3d image import devops-demo-app:local -c demo
mkdir -p k8s
```

Manifiestos `k8s/postgres.yaml` y `k8s/app.yaml`:

```bash
cat > k8s/postgres.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: db
spec:
  replicas: 1
  selector:
    matchLabels:
      app: db
  template:
    metadata:
      labels:
        app: db
    spec:
      containers:
        - name: postgres
          image: postgres:16-alpine
          env:
            - name: POSTGRES_USER
              value: demo
            - name: POSTGRES_PASSWORD
              value: demo
            - name: POSTGRES_DB
              value: demo
          ports:
            - containerPort: 5432
          readinessProbe:
            exec:
              command: ["pg_isready", "-U", "demo"]
            periodSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: db
spec:
  selector:
    app: db
  ports:
    - port: 5432
      targetPort: 5432
EOF

cat > k8s/app.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: app
spec:
  replicas: 1
  selector:
    matchLabels:
      app: app
  template:
    metadata:
      labels:
        app: app
    spec:
      containers:
        - name: api
          image: devops-demo-app:local
          imagePullPolicy: IfNotPresent
          env:
            - name: DATABASE_URL
              value: postgresql://demo:demo@db:5432/demo
          ports:
            - containerPort: 8000
          readinessProbe:
            httpGet:
              path: /health
              port: 8000
            periodSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: app
spec:
  selector:
    app: app
  ports:
    - port: 80
      targetPort: 8000
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: app
spec:
  rules:
    - http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: app
                port:
                  number: 80
EOF
```

Desplegar y probar:

```bash
kubectl apply -f k8s/
kubectl rollout status deployment/db --timeout=120s
kubectl rollout status deployment/app --timeout=120s
kubectl get pods
for i in $(seq 1 30); do curl -sf http://localhost:8080/health && break; sleep 1; done; echo
curl -X POST http://localhost:8080/items -H "Content-Type: application/json" -d '{"name":"teclado"}'; echo
curl http://localhost:8080/items; echo
```

Diagnóstico si algo falla:

```bash
kubectl describe pod -l app=app | tail -30
kubectl logs deployment/app --tail 30
```

Destruir al terminar el día:

```bash
k3d cluster delete demo
```

## Día 5: initContainer, Secret y Kustomize

```bash
cd ~/devops/devops-demo-app
k3d cluster create demo --agents 1 -p "8080:80@loadbalancer"
docker build -t devops-demo-app:local .
k3d image import devops-demo-app:local -c demo
```

initContainer que espera a PostgreSQL (se inserta en `k8s/base/app.yaml`, dentro del `spec` del pod):

```yaml
      initContainers:
        - name: wait-for-db
          image: busybox:1.36
          command: ['sh', '-c', 'until nc -z db 5432; do echo esperando a db; sleep 2; done']
```

Credenciales desde Secret: `POSTGRES_USER` y `POSTGRES_PASSWORD` con `secretKeyRef` a `db-credentials`; en la app `DATABASE_URL` vale `postgresql://$(DB_USER):$(DB_PASSWORD)@db:5432/demo`, con `DB_USER` y `DB_PASSWORD` definidas antes.

Kustomize:

```bash
mkdir -p k8s/base k8s/overlays/dev
git mv k8s/app.yaml k8s/postgres.yaml k8s/base/
# k8s/base/kustomization.yaml lista postgres.yaml y app.yaml
# k8s/overlays/dev/kustomization.yaml: namespace dev, resources (namespace.yaml y ../../base) y secretGenerator db-credentials
kubectl kustomize k8s/overlays/dev
kubectl apply -k k8s/overlays/dev
kubectl -n dev rollout status deployment/db
kubectl -n dev rollout status deployment/app
kubectl -n dev get pods
curl -s -X POST localhost:8080/items -H 'Content-Type: application/json' -d '{"name":"prueba"}'
curl -s localhost:8080/items
k3d cluster delete demo
```

Commits: `139dbd8` (initContainer y Secret) y `d27b633` (Kustomize). Diario: `logs/2026-12-11-dia5.md`.

Lecciones del día 5: `kubectl delete -f` sobre una carpeta con `kustomization.yaml` da un error inocuo; hay que borrar el despliegue de `default` antes de aplicar el overlay (dos Ingress con la misma ruta); el Secret generado lleva sufijo con hash; las credenciales del overlay van en Git solo por ser un laboratorio local.

## Día 6: repo de infraestructura, GHCR y CI endurecido

Repo de infraestructura:

```bash
cd ~/devops
gh repo create devops-demo-infra --public --add-readme --clone
cd devops-demo-infra
mkdir -p terraform kubernetes argocd observability docs
for d in terraform kubernetes argocd observability docs; do touch $d/.gitkeep; done
cp -r ../devops-demo-app/k8s/* kubernetes/
git status --short
git add . && git commit -m "Estructura inicial y manifiestos de Kubernetes" && git push
```

SHA de cada acción (tag a commit):

```bash
cd ~/devops/devops-demo-app
for par in actions/checkout actions/setup-python docker/login-action docker/build-push-action aquasecurity/trivy-action:v0.36.0; do
  repo=${par%%:*}
  tag=${par#*:}
  [ "$tag" = "$par" ] && tag=$(gh api repos/$repo/releases/latest --jq .tag_name)
  sha=$(gh api repos/$repo/commits/$tag --jq .sha)
  echo "$repo $tag $sha"
done
```

Versiones fijadas el 11 dic 2026 en `.github/workflows/ci.yaml`: checkout v7.0.1, setup-python v7.1.0, login-action v4.8.0, build-push-action v7.4.0 y trivy-action v0.36.0. El workflow usa `permissions: contents: read` global y `packages: write` solo en el job `build`. Ese job construye, escanea con Trivy y, solo en `push`, hace login en GHCR y publica `ghcr.io/ehcm7010/devops-demo-app` con las etiquetas del SHA del commit y `latest`.

Comprobar la imagen y desplegarla desde GHCR:

```bash
docker logout ghcr.io
docker pull ghcr.io/ehcm7010/devops-demo-app:latest
```

En `devops-demo-infra/kubernetes/overlays/dev/kustomization.yaml` se añade, con el digest que muestra el pull:

```yaml
images:
  - name: devops-demo-app
    newName: ghcr.io/ehcm7010/devops-demo-app
    digest: sha256:9fad147c58b1d6edfbce017ae73210b50a7754bd840910bf8d1d0b0061e4e25c
```

Prueba en un clúster limpio, sin `docker build` ni `k3d image import`:

```bash
k3d cluster create demo --agents 1 -p "8080:80@loadbalancer"
kubectl apply -k kubernetes/overlays/dev
kubectl -n dev rollout status deployment/db
kubectl -n dev rollout status deployment/app
curl -s -X POST localhost:8080/items -H 'Content-Type: application/json' -d '{"name":"desde-ghcr"}'
curl -s localhost:8080/items
k3d cluster delete demo
```

Commits: `97922f7` (CI en devops-demo-app), `a74092f` (overlay en devops-demo-infra). Diario: `logs/2026-12-11-dia6.md`.

Lecciones del día 6: un tag de acción puede reescribirse y un SHA no; los PR construyen y escanean pero no publican; la imagen en GHCR se descargó sin credenciales; fijar por digest hace el despliegue reproducible y `latest` no.

## Día 7: Argo CD y GitOps

Clúster limpio e instalación de Argo CD:

```bash
k3d cluster create demo --agents 1 -p "8080:80@loadbalancer"
kubectl create namespace argocd
kubectl apply -n argocd --server-side --force-conflicts -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
kubectl -n argocd rollout status deployment/argocd-server
kubectl -n argocd get pods
kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d; echo
```

`--server-side` es necesario porque algunos CRDs superan el límite de tamaño de anotación del `apply` normal. La contraseña del usuario `admin` está en ese Secret y no debe compartirse.

Application en `devops-demo-infra/argocd/demo-app.yaml`:

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: demo-app
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://github.com/ehcm7010/devops-demo-infra.git
    targetRevision: main
    path: kubernetes/overlays/dev
  destination:
    server: https://kubernetes.default.svc
    namespace: dev
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
```

```bash
cd ~/devops/devops-demo-infra
git add argocd/ && git commit -m "Argo CD: Application demo-app" && git push
kubectl apply -f argocd/demo-app.yaml
kubectl -n argocd get applications -w
kubectl -n dev get pods
curl -s -X POST localhost:8080/items -H 'Content-Type: application/json' -d '{"name":"gitops"}'
curl -s localhost:8080/items
```

Prueba de GitOps: cambiar réplicas desde Git y probar selfHeal.

```bash
cat >> kubernetes/overlays/dev/kustomization.yaml <<'EOF'
replicas:
  - name: app
    count: 2
EOF
kubectl kustomize kubernetes/overlays/dev | grep "replicas:"
git add kubernetes/ && git commit -m "Overlay dev: 2 réplicas de la app" && git push
kubectl -n argocd annotate application demo-app argocd.argoproj.io/refresh=hard --overwrite
kubectl -n dev get pods -w
kubectl -n dev scale deployment app --replicas=1
kubectl -n dev get pods -w
```

Interfaz web, en una segunda terminal: `kubectl -n argocd port-forward svc/argocd-server 8081:443` y abrir `https://localhost:8081` con el usuario `admin`. Se usa el puerto 8081 porque el 8080 lo ocupa el Ingress de k3d.

Cierre:

```bash
k3d cluster delete demo
k3d cluster list
```

Commits: `4833350` (Application) y `7040991` (2 réplicas) en devops-demo-infra; `3e87848` (diario del día 7) en devops-journey. Diario: `logs/2026-12-11-dia7.md`.

Lecciones del día 7: Git manda y un cambio manual con `kubectl` es revertido por `selfHeal`; Argo CD revisa Git cada 3 minutos y la anotación `refresh=hard` fuerza la revisión; la Application se aplica a mano una sola vez y el resto sale de Git; el clúster se destruye cada día, así que Argo CD se reinstala al empezar; hay que escribir con cuidado `--replicas=1`, porque un error como `--replicas=1=1` pasó sin quejas.

## Día 8: el CI actualiza el repo de infraestructura

Objetivo: que un `git push` en la app llegue al clúster sin pasos manuales.

1. Token fine-grained de GitHub limitado al repo `devops-demo-infra`, con permiso Contents: Read and write. Se guarda en la app como secret:

```bash
cd ~/devops/devops-demo-app
gh secret set INFRA_REPO_TOKEN
gh secret list
```

2. Job `update-infra` en `.github/workflows/ci.yaml`: depende de `build`, clona `devops-demo-infra` con ese token, cambia el digest con `sed` en `kubernetes/overlays/dev/kustomization.yaml` y hace commit como `github-actions[bot]`. Solo hace commit si el digest cambió; si no, imprime "Sin cambios".

3. Error 403 en el primer push: el token no tenía permiso de escritura. Se corrigió en los ajustes del token y se relanzó con:

```bash
gh run rerun --failed
```

4. Scripts en `devops-demo-infra/scripts/`: `lab-up.sh` crea el clúster k3d `demo`, instala Argo CD y aplica la Application; `lab-down.sh` borra el clúster.

```bash
cd ~/devops/devops-demo-infra
./scripts/lab-up.sh
./scripts/lab-down.sh
k3d cluster list
```

5. Prueba de extremo a extremo: `/version` devolvía 404; se añadió el endpoint y un test, y solo con `git push` llegó al clúster.

```bash
curl -s -o /dev/null -w "%{http_code}\n" localhost:8080/version
printf '\n\n@app.get("/version")\ndef version():\n    return {"version": "v2"}\n' >> app/main.py
# tests/test_version.py usa: with TestClient(app) as client
git add app/main.py tests/test_version.py
git commit -m "Añadir endpoint /version"
git push
gh run watch $(gh run list --limit 1 --json databaseId --jq '.[0].databaseId')
kubectl -n argocd annotate application demo-app argocd.argoproj.io/refresh=hard --overwrite
kubectl -n dev rollout status deployment/app
curl -s localhost:8080/version
```

Resultado: CI con test, build y update-infra en verde; rolling update sin caída; `/version` devolvió `{"version":"v2"}`.

Commits: `f0c64ca` y `2979cbd` en devops-demo-app; `758f1a9` en devops-demo-infra; `1014169` (diario del día 8) en devops-journey. Diario: `logs/2026-12-11-dia8.md`.

Lecciones del día 8: un token con menos permisos de los necesarios da 403, no un error de autenticación; el flujo completo es push, CI, imagen por digest, commit en infra, Argo CD y rolling update; los scripts hacen que crear y destruir el laboratorio sea un solo comando.

## Día 9: Argo CD fijado, Prometheus, Grafana y SLOs

1. Argo CD fijado en `scripts/lab-up.sh` con la variable `ARGOCD_VERSION="v3.6.3"` y la URL entre comillas dobles: `.../argo-cd/${ARGOCD_VERSION}/manifests/install.yaml`. Se probó creando el laboratorio y comprobando la imagen `quay.io/argoproj/argocd:v3.6.3`.

2. Helm v4.3.3 desde el binario oficial, con checksum:

```bash
cd /tmp
curl -fsSLO https://get.helm.sh/helm-v4.3.3-linux-amd64.tar.gz
curl -fsSLO https://get.helm.sh/helm-v4.3.3-linux-amd64.tar.gz.sha256sum
sha256sum -c helm-v4.3.3-linux-amd64.tar.gz.sha256sum
tar -xzf helm-v4.3.3-linux-amd64.tar.gz
sudo install -m 0755 linux-amd64/helm /usr/local/bin/helm
helm version --short
```

3. Prometheus y Grafana con el chart `kube-prometheus-stack` versión 96.2.1. Los valores están en `observability/kube-prometheus-stack-values.yaml` (Alertmanager y monitores de etcd, scheduler, controller-manager y kube-proxy desactivados, retención de 6 horas, selectores abiertos a todos los namespaces):

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update
helm upgrade --install monitoring prometheus-community/kube-prometheus-stack \
  --version 96.2.1 -n monitoring --create-namespace \
  -f observability/kube-prometheus-stack-values.yaml --wait --timeout 8m
kubectl -n monitoring get secret monitoring-grafana -o jsonpath="{.data.admin-password}" | base64 -d; echo
kubectl -n monitoring port-forward svc/monitoring-grafana 3000:80
```

4. Métricas en la app: `prometheus-fastapi-instrumentator==7.1.0` en `requirements.txt` y, en `app/main.py`, `Instrumentator().instrument(app).expose(app)` tras crear la app. Test en `tests/test_metrics.py`. La versión 8.1.1 chocaba con `fastapi==0.115.0` por Starlette; se usó la 7.1.0.

5. En `kubernetes/base/app.yaml`, el Service `app` recibió la etiqueta `app: app` y el puerto se llamó `http`. El ServiceMonitor (`observability/app-servicemonitor.yaml`) y las reglas (`observability/app-slo-rules.yaml`, con `release: monitoring`) se aplican con `kubectl apply`, no con Argo CD, porque dependen de CRDs de Prometheus.

6. SLOs en `docs/slo.md`: disponibilidad 99,5 % (30 días), p95 menor a 300 ms y tasa de error menor a 1 %. Reglas `app:availability:ratio_rate5m` y `app:latency_p95:seconds_5m` más dos alertas. Comprobado con la API de Prometheus: disponibilidad igual a 1.

7. Script `scripts/lab-observability.sh` para instalar todo de una vez después de `lab-up.sh`:

```bash
./scripts/lab-up.sh
./scripts/lab-observability.sh
# al terminar el día
./scripts/lab-down.sh
```

Commits: `aeb836a` (métricas) en devops-demo-app; `797ecee`/`74598b2` (Argo CD fijado), `1314026`, `36e6f76` y `395d1a2` en devops-demo-infra; `4a21245` (diario del día 9) en devops-journey. Diario: `logs/2026-12-11-dia9.md`.

Lecciones del día 9: fijar versiones (Argo CD, charts, librerías); pip se niega a instalar si hay conflicto y el error posterior de importación es solo consecuencia; comprobar siempre `pwd` antes de `git`; los recursos que dependen de CRDs van fuera de la carpeta de Argo CD; las reglas `record` no tienen campo `state` en la API de Prometheus.

## Plantilla de cierre de cada día

```bash
cd ~/devops/devops-demo-app
git status --short
git add . && git commit -m "Descripción del día" && git push

cd ~/devops/devops-journey
cat > logs/AAAA-MM-DD-diaN.md <<'EOF'
# AAAA-MM-DD — Día N

- Qué hice.
- Errores resueltos.
- Pendiente.
EOF
git add . && git commit -m "Día N: resumen" && git push
```

## Lecciones aprendidas

- En Linux Mint usar `UBUNTU_CODENAME` y no `lsb_release -cs` ni un nombre fijo.
- Heredocs solo en bash; no mezclar con fish.
- Esperar a que la app responda antes de hacer `curl` (bucle con `sleep`).
- `pytest.ini` con `pythonpath = .` y `testpaths = tests`; si no, pytest recoge tests de `.venv` y no encuentra `app`.
- `TestClient` necesita `with` para ejecutar el `lifespan` y crear la tabla.
- Revisar `git status --short` antes de `git add .` para no subir entornos virtuales.
- Estar en el directorio correcto antes de comprobar `git status` (repo de la app, no el del diario).
- Las etiquetas de acciones de terceros pueden reescribirse: `trivy-action` fue comprometido en marzo de 2026; usar `v0.36.0` y, más adelante, fijar a un SHA de commit.
- La app reinicia al arrancar en Kubernetes porque PostgreSQL aún no está listo.

## Siguiente: Día 10

1. Loki para logs y paneles en Grafana.
2. Terraform con LocalStack.
3. Subir FastAPI para poder usar `prometheus-fastapi-instrumentator` 8.x.

## Día 10 - Logs con Loki y Alloy

Versiones fijadas: Loki chart 7.7.0 (app 3.6.20), Alloy chart 1.16.1 (app v1.22.1), kube-prometheus-stack 96.2.1.

Archivos en devops-demo-infra:
- observability/loki-values.yaml: modo monolítico, TSDB v13, disco local de 5 Gi, sin autenticación, cachés ni MinIO.
- observability/alloy-values.yaml: Deployment de una réplica con loki.source.kubernetes y etiquetas namespace, pod y container.
- observability/loki-datasource.yaml: ConfigMap con la etiqueta grafana_datasource para añadir Loki a Grafana.
- scripts/lab-observability.sh: instala Prometheus, Loki y Alloy; se puede repetir sin errores.

Comandos de comprobación:
- kubectl port-forward -n monitoring svc/loki 3100:3100
- curl -s http://127.0.0.1:3100/loki/api/v1/labels
- En Grafana Explore: {namespace="dev", container="api"}

Lecciones:
- Promtail está obsoleto; se usa Alloy.
- loki.source.kubernetes en un DaemonSet duplica los logs; se usa una sola réplica.
- Los datasources de Grafana se versionan como ConfigMap.

Estado: laboratorio destruido, repos al día, costo en cero.
Siguiente: probar todo desde cero (lab-down, lab-up, lab-observability), dashboard y alertas con Loki, Terraform con LocalStack y actualizar FastAPI.

## Día 11 - Prueba desde cero, dashboard y alertas

Versiones sin cambios: Argo CD v3.6.3, kube-prometheus-stack 96.2.1, Loki 7.7.0, Alloy 1.16.1.

Prueba desde cero: con el laboratorio destruido, lab-up.sh tardó 2m50s y lab-observability.sh 3m47s. Todo quedó funcionando sin pasos manuales.

Archivos nuevos en devops-demo-infra:
- observability/dashboards/app-overview.json: dashboard de 5 paneles (disponibilidad, p95, tasa de errores, peticiones y logs).
- observability/app-dashboard.yaml: ConfigMap con la etiqueta grafana_dashboard=1; Grafana lo carga solo. Se aplica con kubectl apply --server-side por su tamaño.
- observability/loki-datasource.yaml: se fijó uid: loki para que el dashboard encuentre el datasource.

Prueba de alertas:
- Se desactivó selfHeal en Argo CD y se escaló la base de datos a 0.
- Se generó tráfico a /items durante 7 minutos.
- AppErrorRateHigh pasó a pending (03:53) y a firing (03:58 a 04:05); la disponibilidad mínima fue 0,155.
- Restauración: kubectl apply -f argocd/demo-app.yaml y kubectl -n dev rollout restart deployment/app.

Lecciones:
- La contraseña de Grafana se genera de nuevo en cada cluster; se lee del Secret local.
- En Explore hay que elegir Loki antes de escribir LogQL; con Prometheus, el operador |= da error.
- El filtro |= "404" también coincide con puertos como 40440; usar " 404 ".
- Si la base de datos se recrea vacía, la app devuelve 500 porque init_db solo corre al arrancar. Pendiente: crear la tabla bajo demanda o reintentar.
- Un cambio manual solo persiste si selfHeal está desactivado.
- Comprobar siempre con k3d cluster list que el cluster se destruyó.
- gh project necesita el permiso project y el dueño explícito (--owner ehcm7010).

Estado: laboratorio destruido, tarjeta del día 11 en Done, costo en cero.
Siguiente (día 12): Terraform con LocalStack, actualizar FastAPI (para usar instrumentator 8.x) y hacer la app resistente a una base de datos vacía.


## Día 12 - App resistente, FastAPI 0.168.3 y Terraform con LocalStack

Versiones: fastapi 0.168.3, prometheus-fastapi-instrumentator 8.1.1, starlette 1.11.1, pydantic 2.14.4, prometheus-client 0.26.0, Terraform 1.16.1, proveedor aws 6.75.0, LocalStack 4.14.0. Trabajo en Visual Studio Code con su terminal integrada (bash).

App resistente a base vacía (devops-demo-app): app/database.py define run_with_schema(operation), que ante UndefinedTable ejecuta init_db() y reintenta una vez. GET y POST /items la usan. tests/test_empty_db.py borra la tabla y llama sin lifespan.

Terraform con LocalStack (devops-demo-infra/terraform/localstack):

    docker run -d --name localstack -p 127.0.0.1:4566:4566 -e SERVICES=s3 localstack/localstack:4.14.0
    cd terraform/localstack
    terraform init && terraform validate
    terraform plan -out=tfplan
    terraform apply tfplan
    curl -s localhost:4566/devops-demo-local?versioning
    terraform destroy -auto-approve
    docker rm -f localstack

Notas: las imágenes de LocalStack posteriores a 4.14.0 exigen cuenta y auth token. El .gitignore de devops-demo-infra excluye .terraform/, el estado y tfplan.

Estado: laboratorio destruido, tarjeta del día 12 en Done, costo en cero.

## Extra - Práctica de Python (pasos 1 a 5)

Versiones: Python 3.12.3 (sistema), httpx 0.27.2. Sin laboratorio, costo en cero. Trabajo en Visual Studio Code con su terminal integrada (bash). Detalle de cada script en docs/Guia-Scripts.md.

Ejercicios en devops-journey/practica/: 01_basicos.py (variables, listas, diccionarios, funciones, for e if), 02_entorno.py (os.getenv, archivos, sys.exit), 03_errores.py (try/except y raise), 04_http.py (httpx y códigos HTTP) y 05_json.py (json.loads y umbral de tasa de errores con formato de Prometheus).

Entorno virtual:

    python3 -m venv practica/.venv
    source practica/.venv/bin/activate
    pip install -r practica/requirements.txt

Notas: .venv/ y practica/estado.txt están en .gitignore. Un código de salida distinto de 0 indica fallo al shell y al CI. Un error de red (ConnectError) es distinto de un error HTTP (404). Con {valor:.0%} un 0,5 % se muestra como 0%: usar {valor:.1%}.

Pendiente: paso 6 (pytest para scripts propios) y paso 7 (endpoint GET /items/{id}).

## Día 13 - AWS real: cuenta, IAM limitado y Terraform

Versiones: Terraform 1.16.1, proveedor aws 6.75.0, AWS CLI 2.44.5. Trabajo en Visual Studio Code con su terminal integrada (bash). Costo cero: plan Free de AWS y destrucción el mismo día.

Cuenta y seguridad: cuenta de AWS con plan Free, MFA en el usuario raíz y alerta de presupuesto de gasto cero. Usuario IAM terraform-lab sin acceso a la consola, con la política terraform-lab-s3 (s3:* solo sobre buckets con el prefijo devops-journey-eduardo-). El usuario raíz no se usa para trabajar.

AWS CLI con versión fija y perfil terraform-lab, sin mostrar la clave:

    cd /tmp && curl -fsSLO https://awscli.amazonaws.com/awscli-exe-linux-x86_64-2.44.5.zip
    unzip -q awscli-exe-linux-x86_64-2.44.5.zip
    ./aws/install -i ~/.local/aws-cli -b ~/.local/bin
    IFS=, read -r ID SECRET < <(tail -n 1 RUTA/clave.csv | tr -d '\r')
    aws configure set aws_access_key_id "$ID" --profile terraform-lab
    aws configure set aws_secret_access_key "$SECRET" --profile terraform-lab
    unset ID SECRET
    aws configure set region us-east-1 --profile terraform-lab
    shred -u RUTA/clave.csv

Terraform contra AWS real (devops-demo-infra/terraform/aws, commit 8cea9f7): bucket S3 con versionado y bloqueo de acceso público.

    cd ~/devops/devops-demo-infra/terraform/aws
    terraform init && terraform validate
    terraform plan -out=tfplan
    terraform apply tfplan
    aws s3api get-bucket-versioning --bucket devops-journey-eduardo-lab01 --profile terraform-lab
    terraform destroy -auto-approve
    aws s3api head-bucket --bucket devops-journey-eduardo-lab01 --profile terraform-lab   # debe dar 404

Notas: el proveedor usa profile = "terraform-lab", sin credenciales en el código. aws s3 ls da AccessDenied por diseño de la política. Un MFA de usuario IAM no protege una clave sin consola. Al terminar, la clave de acceso se desactiva en IAM.

Estado: sin recursos en AWS, clave desactivada, costo en cero.
Siguiente (día 14): alertas basadas en logs con el ruler de Loki; pasos 6 y 7 de la práctica de Python.

## Extra - Práctica de Python (pasos 6 y 7)

Versiones: Python 3.12.3, pytest 8.3.3, httpx 0.27.2, FastAPI 0.168.3 (sin cambios). Costo cero: PostgreSQL local con Docker Compose, apagado al terminar. Detalle en docs/Guia-Scripts.md.

Paso 6 (devops-journey, commit 0de63d9): practica/puertos.py (leer_puerto y leer_puertos) y practica/test_puertos.py con 8 tests. pytest==8.3.3 en practica/requirements.txt.

    source practica/.venv/bin/activate
    which python          # debe terminar en practica/.venv/bin/python
    pip install -r practica/requirements.txt
    pytest practica -v

Paso 7 (devops-demo-app, commit f6d147a): GET /items/{id} con 404 ("Item no encontrado") y 422 para ids no numéricos. Test escrito primero en tests/test_item_by_id.py; 9 tests en verde y CI en verde.

    cd ~/devops/devops-demo-app && source .venv/bin/activate
    docker compose up -d db
    pytest -v
    docker compose down

Notas: comprobar el entorno virtual con which python. Comprobar también el mensaje del 404, porque FastAPI ya devuelve "Not Found" si la ruta no existe. Tras un push en devops-demo-app, hacer git pull --rebase en devops-demo-infra por el commit del bot.

Pendiente: limitar el id con Path(ge=1, le=2147483647) para que un id enorme no dé 500; probar httpx2 en los tests.

## Día 14 - Tres ambientes: dev, staging y prod

Versiones sin cambios: Argo CD v3.6.3, postgres 16-alpine, busybox 1.36, FastAPI 0.168.3, pytest 8.3.3. Costo cero: todo en k3d local, destruido al terminar. La observabilidad no se instaló.

Estructura en devops-demo-infra: kubernetes/base (app, postgres, networkpolicies, resources) y un overlay por ambiente (dev, staging, prod) con namespace, contraseña de laboratorio propia, host de Ingress (dev.localhost, staging.localhost, prod.localhost) y réplicas (2, 1 y 2). Un ApplicationSet (argocd/applicationset.yaml) crea una Application por ambiente, con sincronización automática, prune y selfHeal.

Controles de seguridad y operación en la base y los namespaces:
- NetworkPolicies: default-deny de entrada; permitidos Traefik a la app (8000), app a base (5432) y monitoring a la app (8000). Evidencia: una conexión de dev a la base de prod estaba abierta antes y falló después.
- LimitRange (50m y 64Mi de solicitud, 500m y 256Mi de límite) y ResourceQuota (10 pods, 1 CPU y 1Gi solicitados, 2 CPU y 2Gi de límite).
- Pod Security Admission: enforce baseline y warn restricted.

Promoción por digest con scripts/promote.sh (solo dev a staging y staging a prod):

    cd ~/devops/devops-demo-infra
    git pull --rebase
    ./scripts/promote.sh dev staging
    git --no-pager diff
    git add kubernetes/overlays/staging/kustomization.yaml
    git commit -m "Promover imagen de dev a staging (sha256:...)" -m "Co-authored-by: Perplexity <noreply@perplexity.ai>"
    git pull --rebase && git push
    kubectl -n argocd annotate application demo-app-staging argocd.argoproj.io/refresh=hard --overwrite

El flujo se repite con staging y prod. Rollback: git revert del commit de promoción.

App (devops-demo-app, commit 94157e4): GET /items/{id} limita el id con Annotated[int, Path(ge=1, le=2147483647)]. Los ids 0 y 2147483648 devuelven 422. Tests escritos primero (fallaban con 404). 11 tests en verde.

Prueba de versiones distintas: con el Ingress en el puerto 8080 del host, curl con cabecera Host por ambiente.

    curl -s -o /dev/null -w "%{http_code}\n" -H "Host: dev.localhost" http://localhost:8080/items/0

Resultado: dev 422 y staging 404 antes de promover; los tres en 422 tras promover. Los tres ambientes quedaron con el digest 67f64b6c2e49.

Commits en devops-demo-infra: 73a5396, a333ad9, 302e9da, e960803, d0523d9, aacc553, 0196b23, b8e54af; promociones 9cd3001 (staging) y acca389 (prod). Diario: logs/2026-12-21-dia14.md.

Notas: en un case de bash los patrones con > van entre comillas; curl con 000 es fallo de red, no de la app; verificar siempre con grep o git diff que el editor guardó.

Pendiente: aprobación obligatoria para prod (protección de rama y Environments), workflow de promoción con Pull Request, Sealed Secrets para las contraseñas, ServiceMonitor y SLOs para staging y prod, securityContext para el perfil restricted, Trivy bloqueante, Helm. El ruler de Loki sigue pospuesto.

Estado: laboratorio destruido, sin recursos en AWS, costo en cero.

## Día 15 - Promoción con aprobación, SLOs y securityContext

Observabilidad: un solo ServiceMonitor en `monitoring` con `namespaceSelector` para dev, staging y prod; reglas de SLO agregadas con `sum by (namespace)`.

Promoción: en Actions, "Promover imagen", elegir `staging` o `prod`; revisar y fusionar el PR. Requiere el permiso "Allow GitHub Actions to create and approve pull requests". El ambiente `prod` exige revisor, solo acepta `main` y no permite salto a administradores.

Endurecimiento: app con UID y GID 10001, PostgreSQL con 70, wait-for-db con 65534; sin escalada ni capabilities, seccomp RuntimeDefault y Pod Security enforce restricted. Imagen base de Python fijada por digest.

Verificación:

    kubectl get applications -n argocd
    kubectl -n prod exec deployment/app -c api -- id

Pendiente: dashboard de Grafana para los tres ambientes, protección de la rama main, Sealed Secrets con rotación de contraseñas y Helm.


## Día 16 - Sealed Secrets

Versiones: kubeseal y controlador 0.41.2, chart 2.22.0.

Cada ambiente tiene un SealedSecret `db-credentials`, ligado a su namespace. La clave privada está en `~/.config/devops-demo/sealed-secrets-key.yaml`, fuera de Git; `lab-up.sh` la restaura antes de instalar el controlador y se detiene si falta.

Rotar contraseñas (con el laboratorio encendido), probar y subir por Pull Request:

```bash
./scripts/seal-db-secrets.sh
```

La base de datos usa `Recreate` para no superar la ResourceQuota ni tener dos PostgreSQL a la vez. La contraseña anterior sigue en el historial de Git, por eso se reemplazó.
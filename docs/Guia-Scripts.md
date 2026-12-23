# Guía de scripts y código del laboratorio

Ruta sugerida en el repo: `devops-journey/docs/Guia-Scripts.md`.
Cómo leerla: cada sección muestra el archivo, explica qué hace línea por línea y termina con un concepto de Python o Bash para practicar. Los archivos están en los repos `devops-demo-infra` (scripts, Terraform) y `devops-demo-app` (Python, tests, CI).

---

## Parte 1. Scripts de Bash (devops-demo-infra/scripts/)

### Conceptos comunes

- `#!/usr/bin/env bash`: primera línea. Indica con qué programa se ejecuta el archivo.
- `set -euo pipefail`: modo estricto. `-e` detiene el script al primer error; `-u` falla si usas una variable no definida; `-o pipefail` hace que una tubería (`a | b`) falle si cualquier parte falla. Sin esto, un script puede seguir ejecutando pasos después de un error y dejar el laboratorio a medias.
- `"$(dirname "$0")"`: carpeta donde vive el script. Permite ejecutarlo desde cualquier directorio y encontrar archivos con rutas relativas.
- `"${VARIABLE}"`: uso de una variable entre comillas dobles, para evitar problemas con espacios.

### lab-up.sh: crea el laboratorio

```bash
#!/usr/bin/env bash
set -euo pipefail
ARGOCD_VERSION="v3.6.3"
k3d cluster create demo --agents 1 -p "8080:80@loadbalancer"
kubectl create namespace argocd
kubectl apply -n argocd --server-side --force-conflicts -f "https://raw.githubusercontent.com/argoproj/argo-cd/${ARGOCD_VERSION}/manifests/install.yaml"
kubectl -n argocd rollout status deployment/argocd-server --timeout=180s
kubectl -n argocd rollout status deployment/argocd-repo-server --timeout=180s
kubectl apply -f "$(dirname "$0")/../argocd/demo-app.yaml"
echo "Esperando a que Argo CD despliegue la app..."
until kubectl -n dev rollout status deployment/app --timeout=10s 2>/dev/null; do sleep 5; done
kubectl -n dev get pods
```

Paso a paso:

1. `ARGOCD_VERSION="v3.6.3"`: variable con la versión fijada. Cambiar la versión es editar una sola línea.
2. `k3d cluster create demo --agents 1 -p "8080:80@loadbalancer"`: crea un clúster Kubernetes dentro de Docker llamado `demo`, con un nodo servidor y un agente. `-p` publica el puerto 80 del balanceador interno en el 8080 de tu máquina.
3. `kubectl create namespace argocd`: crea el espacio de nombres donde vivirá Argo CD.
4. `kubectl apply ... -f URL`: descarga el manifiesto oficial de Argo CD en esa versión y lo aplica. `--server-side` deja que el servidor combine los cambios (necesario por el tamaño de los CRD) y `--force-conflicts` resuelve conflictos de propiedad de campos.
5. Dos `rollout status`: esperan hasta 180 segundos a que los Deployments `argocd-server` y `argocd-repo-server` estén listos. Si no lo están, el script falla por `set -e`.
6. `kubectl apply -f .../argocd/demo-app.yaml`: registra la Application que le dice a Argo CD qué repo vigilar. A partir de aquí Argo CD despliega la app solo (GitOps).
7. `until ... do sleep 5; done`: bucle que repite el comando hasta que tenga éxito. Aquí espera a que exista y esté listo el Deployment `app` en el namespace `dev`. `2>/dev/null` oculta los errores mientras todavía no existe.
8. `kubectl -n dev get pods`: muestra el resultado final.

Idea para recordar: un script de infraestructura es una lista ordenada de comandos, con esperas explícitas entre pasos que dependen unos de otros.

### lab-down.sh: destruye el laboratorio

```bash
#!/usr/bin/env bash
set -euo pipefail
k3d cluster delete demo
k3d cluster list
```

1. Borra el clúster `demo` y con él todo lo que contenía.
2. Lista los clústeres restantes para confirmar que no queda ninguno. Es lo que mantiene el costo en cero.

### lab-observability.sh: instala la observabilidad

```bash
cd "$(dirname "$0")/.."
PROM_CHART_VERSION="96.2.1"
LOKI_CHART_VERSION="7.7.0"
ALLOY_CHART_VERSION="1.16.1"
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update
helm upgrade --install monitoring prometheus-community/kube-prometheus-stack \
  --version "${PROM_CHART_VERSION}" -n monitoring --create-namespace \
  -f observability/kube-prometheus-stack-values.yaml --wait --timeout 8m
kubectl apply -f observability/app-servicemonitor.yaml
kubectl apply -f observability/app-slo-rules.yaml
helm upgrade --install loki grafana/loki ... --wait --timeout 5m
helm upgrade --install alloy grafana/alloy ... --wait --timeout 5m
kubectl apply -f observability/loki-datasource.yaml
kubectl apply --server-side -f observability/app-dashboard.yaml
kubectl -n monitoring get pods
```

1. `cd "$(dirname "$0")/.."`: se mueve a la raíz del repo, para que las rutas `observability/...` funcionen desde donde lo ejecutes.
2. Tres variables fijan las versiones de los charts de Helm (Prometheus, Loki, Alloy).
3. `helm repo add` y `helm repo update`: registran los repositorios de charts y refrescan el índice.
4. `helm upgrade --install NOMBRE CHART`: instala si no existe y actualiza si ya existe. Por eso el script se puede repetir sin errores (idempotente).
5. `--version`: fija la versión del chart. `-n monitoring --create-namespace`: instala en ese namespace y lo crea si falta. `-f archivo.yaml`: sobrescribe valores por defecto con los tuyos. `--wait --timeout 8m`: no termina hasta que los pods estén listos, con límite de tiempo.
6. El orden importa: primero Prometheus (que trae los CRD ServiceMonitor y PrometheusRule), después los recursos que los usan (`app-servicemonitor`, `app-slo-rules`), luego Loki, Alloy, el datasource de Loki en Grafana y el dashboard.
7. La barra invertida `\` al final de línea continúa el comando en la línea siguiente.

---

## Parte 2. Python: la aplicación (devops-demo-app/app/)

Primero, ideas básicas de Python que verás en todos los archivos:

- Sangría (4 espacios) define los bloques; no hay llaves.
- `import modulo` y `from modulo import cosa`: traen código de otros archivos o librerías.
- `def nombre(argumentos):` define una función. `return` devuelve un valor.
- Diccionarios `{"clave": valor}` y listas `[1, 2, 3]` son las estructuras básicas.
- Un decorador (línea con `@`) añade comportamiento a la función que tiene debajo.
- `with ... as x:` abre un recurso y garantiza que se cierre al terminar el bloque.

### models.py: forma de los datos

```python
from pydantic import BaseModel

class ItemIn(BaseModel):
    name: str

class ItemOut(BaseModel):
    id: int
    name: str
```

Una clase es una plantilla. Pydantic usa estas clases para validar datos: `ItemIn` es lo que el cliente envía (solo `name`, texto) y `ItemOut` lo que la API devuelve (`id` entero y `name`). Si alguien envía `{"name": 5}` o no envía nada, FastAPI responde 422 automáticamente.

### database.py: conexión a PostgreSQL

```python
import os
import psycopg2
from psycopg2 import errors

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://demo:demo@localhost:5432/demo")

def get_conn():
    return psycopg2.connect(DATABASE_URL)

def init_db():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""CREATE TABLE IF NOT EXISTS items (id SERIAL PRIMARY KEY, name TEXT NOT NULL);""")
        conn.commit()

def run_with_schema(operation):
    try:
        return operation()
    except errors.UndefinedTable:
        init_db()
        return operation()
```

1. `os.getenv("DATABASE_URL", valor_por_defecto)`: lee una variable de entorno; si no existe usa el valor por defecto. Así el mismo código funciona en tu máquina, en Docker Compose y en Kubernetes sin cambiarlo (principio de configuración por entorno).
2. `get_conn()`: abre una conexión a la base de datos.
3. `init_db()`: crea la tabla `items` solo si no existe. Un cursor ejecuta sentencias SQL; `commit()` confirma el cambio.
4. `run_with_schema(operation)`: recibe una función como argumento (en Python las funciones son valores). Intenta ejecutarla; si la tabla no existe (`UndefinedTable`), la crea y reintenta una vez. Es la resiliencia a base vacía del día 12. `try/except` captura errores concretos.

### main.py: la API

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(title="DevOps Demo API", lifespan=lifespan)
Instrumentator().instrument(app).expose(app)
```

1. `lifespan`: código que corre al arrancar (antes del `yield`) y al apagar (después). Aquí, crea la tabla al iniciar.
2. `app = FastAPI(...)`: crea la aplicación.
3. `Instrumentator().instrument(app).expose(app)`: mide automáticamente cada petición (contador, latencia) y publica los datos en `/metrics`, que Prometheus recoge.

Endpoints:

- `@app.get("/health")`: devuelve `{"status": "ok"}`. Lo usan las sondas de Kubernetes para saber si la app está viva.
- `@app.get("/items", response_model=list[ItemOut])`: lista los registros. Define una función interna `query()` que ejecuta `SELECT`, y la pasa a `run_with_schema`. Después convierte cada fila (tupla) en un diccionario con una comprensión de lista: `[{"id": r[0], "name": r[1]} for r in rows]`.
- `@app.post("/items", status_code=201)`: crea un registro. `item: ItemIn` hace que FastAPI valide el cuerpo JSON. `INSERT ... VALUES (%s)` con parámetros evita inyección SQL; nunca construyas SQL concatenando texto. `RETURNING id, name` devuelve la fila creada. 201 significa "creado".
- `@app.get("/version")`: devuelve `{"version": "v2"}`. Se usó para probar un despliegue progresivo.

---

## Parte 3. Tests con pytest (devops-demo-app/tests/)

Reglas de pytest: archivos `test_*.py`, funciones `test_*`, y `assert` para afirmar lo esperado. Si un `assert` falla, el test falla. `pytest.ini` indica la carpeta de tests y que el directorio actual está en el path de importación.

- `test_health.py`: llama a `/health` con `TestClient` (un cliente falso que no necesita servidor real) y comprueba código 200 y el cuerpo.
- `test_items.py`: crea un item y comprueba que aparece en la lista. `with TestClient(app) as client` ejecuta el `lifespan`, así que la tabla existe. `any(... for item in ...)` es verdadero si algún elemento cumple la condición.
- `test_metrics.py`: pide `/health` y luego `/metrics`, y comprueba que aparece `http_requests_total`. Valida que la instrumentación funciona.
- `test_version.py`: comprueba que `/version` devuelve `v2`.
- `test_empty_db.py`: borra la tabla con `drop_items()` y usa `TestClient(app)` sin `with`, de modo que `init_db` no corre al arrancar. Así prueba que `run_with_schema` rescata la petición. Es un buen ejemplo de test que reproduce un fallo real.

Para ejecutarlos (con la base levantada): `pytest -v`.

---

## Parte 4. Archivos de empaquetado y CI

### requirements.txt

Lista de dependencias con versión exacta (`==`). Fijar versiones hace las construcciones reproducibles.

### Dockerfile (dos etapas)

1. Etapa `builder`: parte de `python:3.12-slim`, copia `requirements.txt` primero (para aprovechar la caché de capas) e instala dependencias en `/install`.
2. Etapa final: copia solo lo instalado y el código `app`. La imagen resultante es más pequeña y no incluye herramientas de construcción.
3. `CMD [...]`: arranca `uvicorn` (servidor web) escuchando en `0.0.0.0:8000`, accesible desde fuera del contenedor.

### docker-compose.yaml

Define dos servicios: `db` (PostgreSQL 16 con usuario y base `demo`, y un healthcheck con `pg_isready`) y `app` (construida desde el Dockerfile). `depends_on` con `service_healthy` hace que la app arranque solo cuando la base está lista. En la red de Compose, la app llega a la base por el nombre `db`.

### .github/workflows/ci.yaml (GitHub Actions)

Tres trabajos encadenados con `needs`:

1. `test`: levanta un PostgreSQL de servicio, instala dependencias y ejecuta `pytest -v`.
2. `build`: construye la imagen, la escanea con Trivy (severidad crítica) y, solo en `push`, inicia sesión en GHCR y la publica. La salida `digest` identifica la imagen de forma inmutable.
3. `update-infra`: clona el repo de infraestructura con un token, reemplaza con `sed` el digest en `kubernetes/overlays/dev/kustomization.yaml` y hace commit. Si no hay cambios, termina sin error (`git diff --cached --quiet`). Argo CD detecta el commit y despliega.

Las acciones se fijan por hash de commit (con la versión en el comentario) para evitar que una etiqueta movida cambie el comportamiento.

---

## Parte 5. Terraform con LocalStack (devops-demo-infra/terraform/localstack/)

No es Python ni Bash, sino HCL, pero se lee de forma similar:

- `versions.tf`: exige Terraform exactamente 1.16.1 y el proveedor AWS 6.75.0.
- `main.tf`: el bloque `provider "aws"` apunta a LocalStack (`http://localhost:4566`) con credenciales de prueba y omite validaciones que requerirían AWS real. Después declara un bucket S3 `devops-demo-local` con etiquetas y activa el versionado. `aws_s3_bucket.demo.id` es una referencia: Terraform deduce que el versionado depende del bucket y los crea en orden.
- `outputs.tf`: muestra el nombre y el ARN del bucket al terminar.
- Flujo: `terraform init`, `terraform plan`, `terraform apply`, `terraform destroy`.

---

## Parte 6. Ruta de práctica de Python

Ejercicios cortos, uno por sesión, sobre el propio proyecto:

1. Fundamentos: crear un archivo `practica/01_basicos.py` con variables, listas, diccionarios, un `for` y una función. Ejecutarlo con `python3 practica/01_basicos.py`.
2. Leer variables de entorno: reescribir la lectura de `DATABASE_URL` con `os.getenv` y probar con y sin la variable definida.
3. Primer script útil: un `lab-status.py` que llame a `/health` de la app con la librería `httpx` y muestre OK o error. Sirve para entender funciones, `try/except` y códigos de salida (`sys.exit(1)`).
4. Un test nuevo: añadir `tests/test_items_validation.py` que envíe `{}` a `POST /items` y compruebe el código 422.
5. Un endpoint nuevo: `GET /items/{id}` con 404 si no existe (`HTTPException`), más su test.
6. Automatización DevOps: un script que consulte la API de Prometheus y avise si la tasa de errores supera un umbral; útil para el día 13.

Regla de estudio: primero leer, luego modificar una línea y ver qué cambia, y por último escribir desde cero.

---

## Parte 7. Scripts de práctica (devops-journey/practica/)

Entorno: Python 3.12.3 y un entorno virtual en practica/.venv. Se activa con `source practica/.venv/bin/activate` y las librerías salen de practica/requirements.txt (httpx==0.27.2).

### 01_basicos.py

Define variables (texto, entero, booleano), un diccionario de servicios con sus puertos, una lista de herramientas y una función `describir`. Recorre el diccionario con `.items()` y filtra la lista con `if`. Concepto clave: la sangría define los bloques. `"l" in herramienta` pregunta si contiene la letra; `startswith("k")` pregunta si empieza con ella.

### 02_entorno.py

Lee la variable de entorno `LAB_NOMBRE` con `os.getenv` (valor por defecto `demo`), escribe un archivo con `open(..., "w")`, lo lee de vuelta y comprueba el número de líneas. Termina con `sys.exit(0)` o `sys.exit(1)`. Concepto clave: el código de salida es lo que usan el shell y el CI para saber si un paso falló. Se ve con `echo $?`.

### 03_errores.py

Convierte textos a puertos válidos (1 a 49151). `int()` lanza `ValueError` con textos como "abc", y la función lanza el suyo con `raise` si el puerto está fuera de rango. El bucle usa `try/except ValueError` para seguir con la siguiente entrada y contar los errores. Concepto clave: capturar un error concreto y seguir. Probar los límites exactos (0, 49151) detecta fallos de comparación.

### 04_http.py

Con `httpx.get(url, timeout=3.0)` comprueba una lista de URLs. `httpx.RequestError` cubre fallos de red (el servicio no responde); un código distinto de 200 es un fallo HTTP. Muestra el tiempo de respuesta y un resumen, y sale con 1 si hubo algún fallo. Concepto clave: distinguir ConnectError de 404, y fijar siempre un tiempo de espera. Se probó con `python3 -m http.server 8000` como servidor local.

### 05_json.py

Convierte con `json.loads` una respuesta con el formato de Prometheus (`data.result[].metric` y `value`) en diccionarios y listas. Suma las peticiones, calcula la tasa de errores 5xx y la compara con `UMBRAL`. Prometheus entrega los valores como texto, por eso se usa `float()`. Concepto clave: recorrer estructuras anidadas y convertir tipos. Es la base del script de alertas que consultará Prometheus real con httpx.

### Estado de la ruta

Completados: pasos 1 a 5. Pendientes: paso 6 (tests con pytest para scripts propios) y paso 7 (endpoint `GET /items/{id}` con 404 y su test en devops-demo-app).

---

## Parte 8. Terraform contra AWS real (devops-demo-infra/terraform/aws/)

Es el mismo bucket del ejercicio con LocalStack, pero en AWS real. Cambia el proveedor y se añade un bloqueo de acceso público.

### versions.tf y .terraform.lock.hcl

Copiados de terraform/localstack. Fijan Terraform en exactamente 1.16.1 y el proveedor aws en exactamente 6.75.0. El archivo de bloqueo guarda los hashes del proveedor y garantiza que se descargue el mismo binario siempre.

### main.tf

- `provider "aws"`: región us-east-1 y `profile = "terraform-lab"`. El perfil se resuelve en ~/.aws/credentials, así que el código no contiene claves. `default_tags` etiqueta todo lo que se cree.
- `aws_s3_bucket.demo`: el bucket. Su nombre es global en AWS y empieza por el prefijo que permite la política. `force_destroy = true` permite destruirlo aunque tenga objetos o versiones.
- `aws_s3_bucket_versioning.demo`: activa el versionado. Usa `aws_s3_bucket.demo.id`: esa referencia le dice a Terraform que depende del bucket y fija el orden de creación.
- `aws_s3_bucket_public_access_block.demo`: bloquea cualquier acceso público. Es gratuito y es una buena práctica de seguridad.

### outputs.tf

Muestra el nombre, el ARN y la región del bucket al terminar el apply.

### Flujo de trabajo

1. `terraform init` y `terraform validate`: descarga el proveedor y comprueba la sintaxis, sin tocar AWS.
2. `terraform plan -out=tfplan`: calcula lo que se crearía y lo guarda. No crea nada.
3. `terraform apply tfplan`: ejecuta exactamente el plan revisado.
4. Comprobación con la CLI: `aws s3api get-bucket-versioning` y `get-public-access-block`.
5. `terraform destroy -auto-approve` y `aws s3api head-bucket`: debe dar 404.

### Seguridad

- El usuario IAM terraform-lab solo puede usar S3 sobre buckets con el prefijo devops-journey-eduardo-.
- La clave está en ~/.aws/credentials con permisos 600 y se desactiva al terminar el día.
- Si falta un permiso, Terraform falla con AccessDenied: no es un error del código, sino de la política.

### Concepto de Python que aparece aquí

El script que configuró el perfil usó `IFS=, read -r ID SECRET < <(...)`, que en Bash separa una línea por comas y guarda cada parte en una variable. Es el equivalente a `linea.split(",")` en Python, que veremos al leer archivos CSV.

---

## Parte 9. Tests y endpoint nuevo (pasos 6 y 7)

### practica/puertos.py

Contiene `leer_puerto(texto)`, que convierte texto a puerto o lanza `ValueError`, y `leer_puertos(entradas)`, que devuelve dos listas: los válidos y los mensajes de error. Los límites son constantes con nombre. Se sacó a un archivo propio porque un script con bucles al nivel superior no se puede importar sin ejecutarlo. Concepto clave: una función que devuelve datos, en lugar de imprimir, es fácil de probar.

### practica/test_puertos.py

- `assert`: afirma que algo es cierto; si no, el test falla.
- `pytest.raises(ValueError, match="...")`: exige que se lance ese error, con ese texto.
- `@pytest.mark.parametrize`: repite un test con varios datos; cada fila cuenta como un test.
- Se prueban los bordes exactos (1 y 49151) y el valor siguiente al límite.
- Ejercicio: cambiar `>` por `>=` en la función hace fallar `test_limites_validos`. Un test solo sirve si falla cuando el código está mal.
- Se ejecuta con `pytest practica -v`. En un fallo, las líneas con `E` indican el motivo y los valores.

### app/main.py: GET /items/{item_id}

- La parte `{item_id}` de la ruta llega a la función como parámetro; `item_id: int` hace que FastAPI valide el tipo y responda 422 si no es un entero.
- `WHERE id = %s` con `(item_id,)` es una consulta parametrizada: evita inyección SQL.
- `fetchone()` devuelve una fila o `None`. Si es `None`, `raise HTTPException(status_code=404, detail="Item no encontrado")`.
- `run_with_schema` reutiliza la resiliencia a base vacía.

### tests/test_item_by_id.py

Tres tests: item existente (crea con POST y lo pide con su id), item inexistente (404 con el mensaje exacto) y id no numérico (422). Se escribió primero y falló los tres; después se añadió el código. Comprobar el mensaje y no solo el código evita que el test pase por la razón equivocada.

### Estado de la ruta

Completados: pasos 1 a 7. El límite del id con `Path(ge=1, le=2147483647)` quedó hecho el día 14 (ver Parte 10). Pendiente como práctica: probar `httpx2` en los tests.

---

## Parte 10. Tres ambientes y promoción (día 14)

### lab-up.sh: qué cambió

Ya no aplica `argocd/demo-app.yaml`, sino la carpeta `argocd/` completa, que ahora contiene el ApplicationSet. Después espera al controlador del ApplicationSet y recorre los tres namespaces (dev, staging y prod) esperando que cada Deployment `app` esté listo. El resto del script se explicó en la Parte 1.

### argocd/applicationset.yaml

Un ApplicationSet es una plantilla que genera una Application por cada elemento de una lista.

- `generators: list` con tres elementos (`env: dev`, `env: staging`, `env: prod`).
- `goTemplate: true`: permite escribir `{{.env}}` en la plantilla, que se sustituye por cada elemento.
- En la plantilla: nombre `demo-app-{{.env}}`, ruta `kubernetes/overlays/{{.env}}` y namespace `{{.env}}`.
- `syncPolicy.automated` con `prune` y `selfHeal`: Argo CD aplica los cambios de Git y corrige los cambios manuales.

Idea para recordar: agregar un ambiente nuevo es agregar un elemento a la lista, no copiar un archivo entero.

### scripts/promote.sh

```bash
#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

ORIGEN="${1:?Uso: promote.sh <origen> <destino>}"
DESTINO="${2:?Uso: promote.sh <origen> <destino>}"

case "${ORIGEN}->${DESTINO}" in
  "dev->staging"|"staging->prod") ;;
  *) echo "Promoción no permitida: ${ORIGEN} -> ${DESTINO}" >&2; exit 1 ;;
esac

DIGEST="$(grep -oE 'sha256:[0-9a-f]{64}' "kubernetes/overlays/${ORIGEN}/kustomization.yaml" | head -n1)"
[ -n "${DIGEST}" ] || { echo "No se encontró un digest en ${ORIGEN}" >&2; exit 1; }

sed -i "s|digest: sha256:.*|digest: ${DIGEST}|" "kubernetes/overlays/${DESTINO}/kustomization.yaml"
echo "Promovido ${DIGEST} de ${ORIGEN} a ${DESTINO}"
```

Paso a paso:

1. `set -euo pipefail` y `cd "$(dirname "$0")/.."`: modo estricto y moverse a la raíz del repo (Parte 1).
2. `ORIGEN="${1:?Uso: ...}"`: toma el primer argumento. El signo `:?` hace que, si falta, el script termine con ese mensaje de uso. Lo mismo con `DESTINO` y el segundo argumento.
3. `case "${ORIGEN}->${DESTINO}" in ... esac`: une los dos argumentos en un texto y lo compara con patrones. Solo `dev->staging` y `staging->prod` pasan (`;;` cierra cada caso). Cualquier otra combinación cae en `*)`, escribe el error en la salida de errores (`>&2`) y sale con código 1. Los patrones van entre comillas porque `>` sin comillas es una redirección de bash.
4. `grep -oE 'sha256:[0-9a-f]{64}' archivo`: `-o` muestra solo la parte que coincide y `-E` activa expresiones regulares extendidas. El patrón es `sha256:` seguido de exactamente 64 caracteres hexadecimales. `head -n1` se queda con la primera coincidencia.
5. `[ -n "${DIGEST}" ] || { ...; exit 1; }`: `-n` pregunta si el texto no está vacío. Si está vacío, escribe el error y sale. Evita escribir un digest vacío en el destino.
6. `sed -i "s|digest: sha256:.*|digest: ${DIGEST}|"`: reemplaza en el archivo del destino la línea del digest. Se usan comillas dobles para que bash sustituya `${DIGEST}`, y `|` como separador porque el digest no lo contiene.
7. `echo`: informa qué se promovió.

Pruebas hechas: sin argumentos (error de uso), `dev prod` (no permitido, código 1) y `dev staging` repetido (idempotente: no hay cambios en `git diff`).

Idea para recordar: validar los argumentos al inicio y fallar con un mensaje claro es lo que hace seguro a un script que toca producción. Equivale en Python a validar con `if` y `sys.exit(1)`.

### NetworkPolicies, LimitRange y ResourceQuota

Son manifiestos YAML en `kubernetes/base/`, sin scripts.

- `default-deny-ingress`: bloquea toda entrada a los pods del namespace.
- Después se permite solo lo necesario: Traefik a la app (puerto 8000), la app a la base (5432) y monitoring a la app (8000).
- `LimitRange`: valores por defecto de CPU y memoria para pods que no los declaran.
- `ResourceQuota`: tope total del namespace (pods, CPU y memoria).

### app/main.py: validación del id

```python
from typing import Annotated
from fastapi import FastAPI, HTTPException, Path

def get_item(item_id: Annotated[int, Path(ge=1, le=2147483647)]):
```

- `Annotated[int, Path(...)]`: un entero con reglas añadidas. `ge=1` significa mayor o igual que 1 y `le=2147483647` menor o igual que ese máximo (el mayor entero de 32 bits que acepta PostgreSQL en `SERIAL`).
- FastAPI rechaza con 422 un id fuera de rango, antes de consultar la base.
- Tests nuevos en `tests/test_item_by_id.py`: id 0 y id 2147483648, ambos esperan 422. Se escribieron primero y fallaron con 404 (comprobado), luego se añadió la validación y pasaron los 11 tests.

### Estado de la ruta

Completado el pendiente de limitar el id. Sigue pendiente probar `httpx2` en los tests.


## Parte 11. Workflow de promoción (día 15)

Archivo: `devops-demo-infra/.github/workflows/promote.yaml`.

- `workflow_dispatch`: se lanza a mano y pide el destino (`staging` o `prod`).
- `permissions`: el token solo escribe contenido y Pull Requests.
- `concurrency`: evita dos promociones simultáneas al mismo ambiente.
- `environment`: aplica las reglas del ambiente; en `prod` espera aprobación antes de ejecutar pasos.
- `checkout` fijado por SHA.
- `case`: deduce el origen (staging viene de dev, prod viene de staging).
- `promote.sh`: copia el digest, sin cambios en el script.
- `git diff --quiet`: si no hay cambios, termina con "Nada que promover".
- Si los hay: rama nueva, commit como bot, push y `gh pr create`.


## Parte 12. practica/08_digests.py (paso 8)

Lee el digest de cada overlay de `devops-demo-infra` y avisa si difieren.

- `Path`: arma rutas y lee archivos.
- `re.search`: busca el patrón del digest.
- `raise ValueError`: se detiene con un mensaje si falta.
- Diccionario: guarda un digest por ambiente.
- `set`: elimina repetidos; un solo valor significa que son iguales.
- Límite: compara Git, no lo que corre en el clúster.


## Parte 13. Sealed Secrets (día 16)

### scripts/seal-db-secrets.sh
- `set -euo pipefail`: se detiene ante errores o variables sin definir.
- `cd "$(dirname "$0")/.."`: va a la raíz del repositorio.
- `for ns in dev staging prod`: repite por ambiente.
- `openssl rand -hex 24`: genera una contraseña aleatoria.
- `kubectl create secret ... --dry-run=client -o yaml`: construye el Secret sin crearlo.
- `kubeseal --format yaml`: lo cifra; `>` guarda el resultado.

### scripts/lab-up.sh: qué cambió
- Comprueba con `-f` que existe la clave y, si falta, sale con `exit 1`.
- Crea el namespace con Pod Security restricted, aplica la clave e instala el chart con versión fija.


## Parte 14. practica/09_secretos.py (paso 9)

Comprueba que dev, staging y prod no usen `secretGenerator` y que tengan `db-sealedsecret.yaml`.

- Lista `problemas`: acumula los fallos.
- `in`: busca un texto dentro de otro.
- `.exists()`: comprueba que un archivo existe.
- `sys.exit(1)`: termina con error para que un pipeline se detenga.
- Probado en ambos casos: código 0 con todo correcto y 1 al ocultar el archivo de dev.
- Límite: no detecta secretos escritos en otros archivos.
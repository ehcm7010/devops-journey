# devops-journey

Diario público de mi ruta hacia un puesto de DevOps y plataforma. Cada día construyo un laboratorio, lo documento y lo destruyo al terminar para mantener el costo en cero.

## Documentos

- [Plan hasta mayo de 2027](PLAN.md)
- [Resumen de los días 1 a 9: comandos finales y lecciones](docs/Resumen-DevOps-Days-1-9.md)
- [Registro completo de la conversación (PDF)](docs/registro-conversacion.pdf)

## Repositorios del laboratorio

- [devops-demo-app](https://github.com/ehcm7010/devops-demo-app): API FastAPI con PostgreSQL, tests, CI con Trivy y publicación de la imagen en GHCR.
- [devops-demo-infra](https://github.com/ehcm7010/devops-demo-infra): manifiestos de Kubernetes con Kustomize, Argo CD, Prometheus, Grafana, SLOs y scripts para crear y destruir el laboratorio.

## Diario

| Día | Tema | Entrada |
|---|---|---|
| 1 | Herramientas y repositorio de registro | [dia-01](logs/dia-01.md) |
| 2 | Aplicación de prueba con Docker Compose | [2026-12-11](logs/2026-12-11.md) |
| 3 | Tests con pytest y CI en GitHub Actions | [dia 3](logs/2026-12-11-dia3.md) |
| 4 | Kubernetes con k3d | [dia 4](logs/2026-12-11-dia4.md) |
| 5 | initContainer, Secret y Kustomize | [dia 5](logs/2026-12-11-dia5.md) |
| 6 | Repositorio de infraestructura, GHCR y CI endurecido | [dia 6](logs/2026-12-11-dia6.md) |
| 7 | Argo CD y GitOps | [dia 7](logs/2026-12-11-dia7.md) |
| 8 | El CI actualiza el digest de la imagen en infraestructura | [dia 8](logs/2026-12-11-dia8.md) |
| 9 | Argo CD fijado, Prometheus, Grafana y SLOs | [dia 9](logs/2026-12-11-dia9.md) |

## Próximos pasos

Loki para logs, Terraform con LocalStack y actualización de FastAPI.

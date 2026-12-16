# Print Orders (вариант 20)

[![pipeline](https://github.com/ORG/REPO/actions/workflows/pipeline.yml/badge.svg)](https://github.com/ORG/REPO/actions/workflows/pipeline.yml)

## Запуск
export POSTGRES_PASSWORD=secret
docker compose up -d --build
curl http://localhost:8000/health

## API
- POST /api/v1/print-orders
- GET  /api/v1/print-orders
- GET  /api/v1/print-orders/{id}
- GET  /api/v1/print-orders/{id}/actions
- POST /api/v1/print-orders/{id}/actions/{action}
- GET  /api/v1/print-orders/{id}/history
- GET  /health

Роли: client, manager, prepress, production, system.
Передаются в X-Role, имя исполнителя — в X-Actor.


---
title: BELF integrations v1
saasRef: e3d8b8142a65f19d3ac4bdfa0108c8641df6eb12
apiVersion: "1.0.0"
openapiSha256: d8ef2b416a1f9a6c350a2d6c3f3dd4da474f09224e6f721ded3781d86fe5703e
mcpRef: 50fb628110b8e4135cb37de534fd8341a002d2e75563f61e9e78f16f6dbd8db7
---

# BELF integrations v1

Первый release отделяет публичную интеграцию от внутренней БД и исходников
SaaS. Consumers используют только версионированный REST API; MCP — отдельный
database-free adapter двух transports.

## Release evidence

| Компонент | Зафиксированное значение |
| --- | --- |
| `belf-saas` commit | `e3d8b8142a65f19d3ac4bdfa0108c8641df6eb12` |
| API version | `1.0.0` |
| OpenAPI SHA-256 | `d8ef2b416a1f9a6c350a2d6c3f3dd4da474f09224e6f721ded3781d86fe5703e` |
| `belf-mcp` commit | `50fb628110b8e4135cb37de534fd8341a002d2e75563f61e9e78f16f6dbd8db7` |

Документационный build проверяет первые три значения против
`contracts/contract.lock.json`; MCP ref обязан быть полным Git object id. Ни
branch, ни short SHA, ни contract, скачанный во время runtime, не являются
release input.

## Публичные интерфейсы

- REST: `https://cloud.belf.uz/api/v1`
- Remote MCP: `https://mcp.belf.uz/mcp`
- MCP health: `https://mcp.belf.uz/healthz`
- [OpenAPI download](../downloads/integrations-v1.openapi.json)
- [Postman collection](../downloads/belf-integrations-v1.postman_collection.json)

REST включает семь операций. MCP предоставляет шесть project/task tools через
одну factory для stateless Streamable HTTP и stdio. MCP не имеет Prisma, SQL,
Supabase client, migrations или прямого доступа к BELF database.

## Порядок rollout

1. Развернуть SaaS commit из release lock и применить обе forward-only
   integrations migrations.
2. Выполнить SaaS staging smoke, затем включить
   `BELF_INTEGRATIONS_V1_ENABLED=true` постепенно.
3. Собрать MCP image по полному MCP SHA. Container build остаётся обязательным
   CI gate; локальный Docker Desktop в ходе подготовки не предоставил рабочий
   engine, поэтому локальный container build не заявлен как пройденный.
4. Развернуть один MCP canary instance и проверить `/healthz`, 401 без token и
   405 для GET/DELETE `/mcp`.
5. Создать короткоживущий `read_write` token только в выделенной canary
   организации, проверить список tools, чтение и одну задачу с точным replay
   того же UUID/body. После проверки отозвать token.
6. Расширять трафик, наблюдая 401/403/409/429/5xx и upstream latency.
7. После настройки Cloudflare Pages project вручную запустить deploy workflow
   документации из `main` через GitHub `production` environment.

Полный негативный suite не запускается на production: malformed Host/Origin,
body больше 1 MiB, искусственные timeout/conflict и invalid/expired credentials
остаются CI/staging тестами. Production canary ограничен выделенным проектом и
одним идемпотентным write.

## Rollback

- MCP: убрать новый image из traffic и вернуть предыдущий digest/full-SHA tag;
  отозвать canary token.
- SaaS API: выключить `BELF_INTEGRATIONS_V1_ENABLED`; forward-only migrations и
  token revoke UI оставить на месте.
- Документация: повторно развернуть предыдущий проверенный `site/` artifact.

Database rollback для MCP отсутствует: сервис не владеет durable state.

## Browser core и мониторинг

BELF core продолжает работать в браузере без desktop client. Только независимый
модуль `employee-monitoring` может требовать установленный клиент. Его
выключение не удаляет данные и не должно нарушать projects/tasks, REST или MCP
core.

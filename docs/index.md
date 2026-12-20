# Документация BELF

Здесь собраны устройство продукта, установка desktop client, варианты
развёртывания, стабильный REST API v1, MCP-подключение и проверяемые примеры для
сторонних разработчиков.

Документация строится из зафиксированного OpenAPI-контракта BELF `1.0.0`.
BELF core работает в браузере без desktop client. Установленный клиент может
понадобиться только отдельному модулю `employee-monitoring`.

## Начните здесь

- [Как устроен BELF](product/overview.md) — что работает в браузере и когда
  отдельному модулю нужен установленный клиент.
- [Скачать и установить клиент](desktop/download-and-install.md) — официальный
  источник, проверка пакета и границы поддержки платформ.
- [Варианты развёртывания](deployment/options.md) — managed cloud и self-hosted
  без неподтверждённых обещаний о провайдере или регионе.
- [Быстрый старт](getting-started/index.md) — создать собственный token, вызвать
  `/me`, прочитать проект и безопасно выполнить одну запись.
- [Токены, scopes и роли](getting-started/tokens-and-scopes.md) — точная модель
  авторизации.
- [REST API](getting-started/rest-api.md) — copy-paste-safe curl examples.
- [Remote MCP](mcp/remote.md) и [stdio MCP](mcp/stdio.md) — один tool layer с
  разными transports.

## Контракт и коллекция

- [OpenAPI 1.0.0](downloads/integrations-v1.openapi.json)
- [Postman collection](downloads/belf-integrations-v1.postman_collection.json)
- [Справочник ошибок](reference/errors.md)

Контракт, generated reference и downloads проверяются offline при каждом
изменении. Ручная документация не добавляет endpoints, fields или error codes,
которых нет в OpenAPI.

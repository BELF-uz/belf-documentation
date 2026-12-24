# Документация BELF

В браузере можно работать с задачами, сотрудниками и проектами. Для сбора
данных на компьютере может понадобиться отдельное приложение.

## Работа в организации

- [Как устроен BELF](product/overview.md)
- [Установка приложения](desktop/download-and-install.md)
- [Обновление и поддержка](desktop/update-and-support.md)
- [Облачное и локальное развёртывание](deployment/options.md)

## Модули

- [Разработчикам](developers/modules/cli.md) — создайте и упакуйте Calendar локально.
- [Администраторам](admin/modules/buy-enable-install.md) — проверьте условия подключения и права сотрудников.
- [Диагностика](admin/modules/troubleshooting.md) — определите, почему модуль недоступен.

## Интеграции

Справочник описывает контракт OpenAPI 1.0.0. Доступность API и MCP зависит
от версии сервера и настроек организации. Если в личных настройках нет вкладки
«Интеграции», уточните доступность функции у администратора.

- [Быстрый старт](getting-started/index.md) и [права токенов](getting-started/tokens-and-scopes.md)
- [Примеры REST API](getting-started/rest-api.md) и [работа в Postman](getting-started/postman.md)
- [Удалённый MCP](mcp/remote.md) и [локальный MCP](mcp/stdio.md)
- [Справочник ошибок](reference/errors.md)

## Скачать

- [Спецификация OpenAPI](downloads/integrations-v1.openapi.json)
- [Коллекция Postman](downloads/belf-integrations-v1.postman_collection.json)

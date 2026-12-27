---
title: Руководства и SDK
description: Разработка модулей с BELF SDK, интеграции через REST API и MCP, установка и администрирование BELF
hide:
  - toc
---

<div class="belf-hero" markdown>
<div class="belf-hero__brand" aria-hidden="true">BELF<span>.</span></div>

# Документация BELF

<p class="belf-hero__lead">
Соберите модуль с BELF SDK, подключите внешнее приложение через REST API
или MCP, настройте BELF для своей организации.
</p>

<div class="belf-hero__actions" markdown>
[Создать модуль](developers/modules/cli.md){ .md-button .md-button--primary }
[Установить клиент](desktop/download-and-install.md){ .md-button }
</div>
</div>

## Руководства

<div class="belf-paths" markdown>
<div class="belf-path" markdown>
### Разработка модулей

Создайте Calendar, проверьте контракт и соберите пакет `.belf.zip`.

[Устройство модуля](developers/modules/overview.md)
</div>
<div class="belf-path" markdown>
### Администрирование

Подключите модуль к организации и проверьте права сотрудников.

[Подключение и установка](admin/modules/buy-enable-install.md)
</div>
<div class="belf-path" markdown>
### Интеграции

Получите токен и выполните первый запрос к проектам или задачам.

[Начать работу с API](getting-started/index.md)
</div>
</div>

## Работа в организации

В браузере можно работать с задачами, сотрудниками и проектами. Для функций,
которые используют данные с компьютера, модулю может понадобиться отдельное
приложение.

- [Как устроен BELF](product/overview.md)
- [Обновление и поддержка](desktop/update-and-support.md)
- [Облачное и локальное развёртывание](deployment/options.md)
- [Диагностика недоступного модуля](admin/modules/troubleshooting.md)

## Интеграции

Справочник описывает контракт OpenAPI 1.0.0. Доступность API и MCP зависит
от версии сервера и настроек организации. Если в личных настройках нет вкладки
«Интеграции», уточните доступность функции у администратора.

- [Права токенов](getting-started/tokens-and-scopes.md)
- [Примеры REST API](getting-started/rest-api.md) и [работа в Postman](getting-started/postman.md)
- [Удалённый MCP](mcp/remote.md) и [локальный MCP](mcp/stdio.md)
- [Справочник ошибок](reference/errors.md)

## Файлы для интеграции

- [Спецификация OpenAPI](downloads/integrations-v1.openapi.json)
- [Коллекция Postman](downloads/belf-integrations-v1.postman_collection.json)

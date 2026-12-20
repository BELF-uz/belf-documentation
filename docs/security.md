# Безопасность

## Модель доступа

Пользователь создаёт только свой собственный токен в
`/account/integrations`. Токен наследует организацию и личные проектные роли,
ограничивается scopes и живёт не более 30 дней. На каждом входе SaaS проверяет
в порядке: организация → модуль включён → право. `VIEWER` остаётся read-only
даже с write scope.

Отзывайте токен сразу после теста, ухода сотрудника или подозрения на утечку.
Отзыв действует для новых REST/MCP запросов; уже выданное значение повторно не
показывается.

## Хранение и передача

- Используйте HTTPS и production URL `https://cloud.belf.uz/api/v1` или
  `https://mcp.belf.uz/mcp`.
- Храните секрет в secret manager/environment MCP host, а не в Git, Markdown,
  CLI arguments, URL, query string или Postman export.
- Передавайте его только через `Authorization: Bearer $BELF_TOKEN` для REST и
  remote MCP либо через environment stdio host.
- Редактируйте Authorization, cookies, response body и stack traces перед
  логированием. Для поддержки сохраняйте безопасный `requestId`.
- Не следуйте redirect с Authorization на другой origin.

Участники API возвращаются без email. Ошибка `resource.not_found` не раскрывает,
существует ли чужой ресурс или организация.

## Браузер и monitoring client

BELF core **не требует desktop client** и остаётся полноценным browser SaaS.
Только независимый модуль `employee-monitoring` может требовать установленный
клиент для функций мониторинга сотрудников. Выключение этого модуля не должно
ломать проекты, задачи, REST API или MCP core.

Мониторинг должен иметь отдельные manifest permissions, явное включение
организацией и собственную политику персональных данных. Integration token core
не даёт неявного доступа к данным мониторинга.

## Клиенты и повторы

Проверяйте TLS, ограничивайте timeout и не ретрайте write новым UUID. Remote MCP
принимает token только из Authorization и не позволяет request’у заменить
upstream URL. Stdio резервирует stdout для протокола и не выводит секрет в
stderr.

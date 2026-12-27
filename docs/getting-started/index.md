# Быстрый старт

Интеграционный API работает через обычный BELF в браузере. BELF core **не
требует desktop client**. Установленный клиент нужен только функциям отдельного
модуля `employee-monitoring`, если организация его включила.

Примеры рассчитаны на среду с включённым API интеграций v1 и оболочку Bash.
Если вкладки «Интеграции» нет, уточните у администратора, доступна ли функция
в вашей версии. Для записи выберите тестовый проект.

## 1. Создайте свой токен

1. Войдите в BELF под своей учётной записью.
2. Откройте `/account/integrations` (**Личные настройки → Интеграции**).
3. Выберите профиль `read_only` или `read_write` и срок не более **30 дней**.
4. Создайте собственный токен и сохраните показанное значение: увидеть его
   второй раз нельзя.

Токен действует только от имени создавшего его участника. Администратор не
может выпустить токен за другого сотрудника.

Загрузите секрет в переменную окружения без записи в shell history:

```bash
read -rsp "BELF token: " BELF_TOKEN
export BELF_TOKEN
printf '\n'
```

## 2. Проверьте контекст

```bash
curl --fail-with-body --silent --show-error \
  -H "Authorization: Bearer $BELF_TOKEN" \
  https://cloud.belf.uz/api/v1/me
```

Ответ `/me` содержит `actorId`, `organizationId`, фактические `scopes` и
`expiresAt`. Если модуль проектов выключен для организации, API вернёт
`integration.module_disabled` до проверки проектной роли.

## 3. Найдите проект и задачи

```bash
curl --fail-with-body --silent --show-error \
  -H "Authorization: Bearer $BELF_TOKEN" \
  "https://cloud.belf.uz/api/v1/projects?limit=25"
```

Замените `project_demo` идентификатором проекта из ответа.

```bash
BELF_PROJECT_ID="project_demo"
curl --fail-with-body --silent --show-error \
  -H "Authorization: Bearer $BELF_TOKEN" \
  "https://cloud.belf.uz/api/v1/projects/$BELF_PROJECT_ID/tasks?limit=25"
```

## 4. Выполните одну запись

Нужны профиль `read_write`, scope `tasks:write` и проектная роль с правом
записи. Один UUID обозначает одну логическую операцию:

```bash
BELF_REQUEST_ID="10000000-0000-4000-8000-000000000010"
curl --fail-with-body --silent --show-error \
  -X POST \
  -H "Authorization: Bearer $BELF_TOKEN" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: $BELF_REQUEST_ID" \
  -d '{"title":"Проверить интеграцию"}' \
  "https://cloud.belf.uz/api/v1/projects/$BELF_PROJECT_ID/tasks"
```

При сетевой неопределённости повторяйте запрос с тем же UUID и тем же телом.
Подробнее: [идемпотентность и повторы](../guides/idempotency-and-retries.md).

## 5. Отзовите токен

Вернитесь в `/account/integrations`, отзовите тестовый токен и удалите секрет
из текущего процесса:

```bash
unset BELF_TOKEN BELF_PROJECT_ID BELF_REQUEST_ID
```

Дальше можно настроить [REST API](rest-api.md),
[remote MCP](../mcp/remote.md) или [локальный stdio MCP](../mcp/stdio.md).

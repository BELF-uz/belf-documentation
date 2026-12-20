# Работа с REST API

Базовый URL v1 неизменяем: `https://cloud.belf.uz/api/v1`. Передавайте токен
только как Bearer header. Не помещайте его в URL, query string или JSON body.

## Общие headers

```text
Authorization: Bearer $BELF_TOKEN
Content-Type: application/json
X-Request-Id: request_demo
```

`X-Request-Id` необязателен и помогает сопоставить запрос с аудитом. Для каждой
записи обязателен отдельный `Idempotency-Key` в формате UUID.

## Контекст и чтение

Сначала проверьте токен:

```bash
curl --fail-with-body --silent --show-error \
  -H "Authorization: Bearer $BELF_TOKEN" \
  https://cloud.belf.uz/api/v1/me
```

Затем получите задачи видимого проекта:

```bash
BELF_PROJECT_ID="project_demo"
curl --fail-with-body --silent --show-error \
  -H "Authorization: Bearer $BELF_TOKEN" \
  "https://cloud.belf.uz/api/v1/projects/$BELF_PROJECT_ID/tasks?limit=25"
```

## Создание задачи

```bash
BELF_REQUEST_ID="10000000-0000-4000-8000-000000000020"
curl --fail-with-body --silent --show-error \
  -X POST \
  -H "Authorization: Bearer $BELF_TOKEN" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: $BELF_REQUEST_ID" \
  -d '{"title":"Подготовить релиз","priority":"HIGH","dueAt":"2026-12-31T12:00:00Z"}' \
  "https://cloud.belf.uz/api/v1/projects/$BELF_PROJECT_ID/tasks"
```

Сохраните `id` и `version` ответа. `description`, `assigneeId` и `dueAt` могут
быть `null`.

## Изменение задачи

```bash
BELF_TASK_ID="task_demo"
BELF_REQUEST_ID="10000000-0000-4000-8000-000000000021"
curl --fail-with-body --silent --show-error \
  -X PATCH \
  -H "Authorization: Bearer $BELF_TOKEN" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: $BELF_REQUEST_ID" \
  -d '{"version":1,"status":"IN_PROGRESS"}' \
  "https://cloud.belf.uz/api/v1/tasks/$BELF_TASK_ID"
```

`version` реализует optimistic concurrency. При `task.version_conflict`
прочитайте актуальную задачу и решите конфликт до новой логической операции с
новым UUID.

## Комментарий

```bash
BELF_REQUEST_ID="10000000-0000-4000-8000-000000000022"
curl --fail-with-body --silent --show-error \
  -X POST \
  -H "Authorization: Bearer $BELF_TOKEN" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: $BELF_REQUEST_ID" \
  -d '{"body":"Готово к проверке"}' \
  "https://cloud.belf.uz/api/v1/tasks/$BELF_TASK_ID/comments"
```

Успешная запись возвращает созданный или обновлённый объект. Ошибка всегда
использует [стабильный envelope](../reference/errors.md). API не следует
redirect’ам клиента и может отвечать `Retry-After` при 409/429.

Полные поля и статусы находятся в [сгенерированном справочнике](../api/get_integration_context.md).

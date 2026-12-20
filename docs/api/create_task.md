# Создать задачу

<span class="verb post">POST</span> <code class="endpoint">/projects/{projectId}/tasks</code>

Метод: `POST`. Путь: `/projects/{projectId}/tasks`.

Создаёт одну задачу в видимом проекте. Приоритет по умолчанию — `MEDIUM`.

Идентификатор операции: `create_task`.

## Параметры

| Имя | Где | Тип | Обязательный | Ограничения |
| --- | --- | --- | --- | --- |
| `projectId` | path | string | да | minLength: `1`; maxLength: `128` |
| `X-Request-Id` | header | string | нет | minLength: `1`; maxLength: `128` |
| `Idempotency-Key` | header | string | да | uuid |

## JSON body

| Поле | Тип | Обязательный | Ограничения |
| --- | --- | --- | --- |
| `assigneeId` | string / null | нет | minLength: `1`; maxLength: `128`; nullable |
| `description` | string / null | нет | maxLength: `20000`; nullable |
| `dueAt` | string / null | нет | date-time; nullable |
| `priority` | string | нет | enum: `LOW`, `MEDIUM`, `HIGH`, `CRITICAL` |
| `title` | string | да | minLength: `1`; maxLength: `200` |

### Пример тела

```json
{
  "assigneeId": null,
  "description": null,
  "dueAt": "2026-12-31T12:00:00Z",
  "priority": "LOW",
  "title": "Подготовить релиз"
}
```

## Идемпотентность

`Idempotency-Key` — UUID одной логической записи. При безопасном повторе отправляйте тот же UUID и неизменённый запрос.

## Ответы

| HTTP status | Описание | Схема |
| --- | --- | --- |
| `201` | Create a task | object |
| `400` | Invalid request | object |
| `401` | Missing, invalid, expired or revoked token | object |
| `403` | Module, scope or project permission denied | object |
| `404` | Resource not found or not visible | object |
| `409` | Idempotency or task version conflict | object |
| `429` | Rate limit exceeded | object |
| `500` | Internal error | object |
| `503` | Integrations API disabled | object |

### Пример успешного ответа

```json
{
  "assigneeId": null,
  "createdAt": "2026-12-31T12:00:00Z",
  "description": null,
  "dueAt": "2026-12-31T12:00:00Z",
  "id": "resource_demo",
  "key": "BELF-42",
  "number": 1,
  "priority": "LOW",
  "projectId": "project_demo",
  "status": "TODO",
  "title": "Подготовить релиз",
  "updatedAt": "2026-12-31T12:00:00Z",
  "version": 1
}
```

Все ошибочные ответы используют стабильный envelope. См. [каталог ошибок](../reference/errors.md).

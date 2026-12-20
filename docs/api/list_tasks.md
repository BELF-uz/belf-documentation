# Задачи проекта

<span class="verb get">GET</span> <code class="endpoint">/projects/{projectId}/tasks</code>

Метод: `GET`. Путь: `/projects/{projectId}/tasks`.

Возвращает задачи проекта и поддерживает поиск по заголовку или точному ключу.

Идентификатор операции: `list_tasks`.

## Параметры

| Имя | Где | Тип | Обязательный | Ограничения |
| --- | --- | --- | --- | --- |
| `projectId` | path | string | да | minLength: `1`; maxLength: `128` |
| `q` | query | string | нет | minLength: `1`; maxLength: `200` |
| `cursor` | query | string | нет | minLength: `1`; maxLength: `2048` |
| `limit` | query | integer | нет | minimum: `1`; maximum: `100` |
| `X-Request-Id` | header | string | нет | minLength: `1`; maxLength: `128` |

## Пагинация

Передайте возвращённый `nextCursor` как следующий `cursor`. Значение непрозрачно; не разбирайте и не изменяйте его. `null` означает конец списка.

## Ответы

| HTTP status | Описание | Схема |
| --- | --- | --- |
| `200` | List project tasks | object |
| `400` | Invalid request | object |
| `401` | Missing, invalid, expired or revoked token | object |
| `403` | Module, scope or project permission denied | object |
| `404` | Resource not found or not visible | object |
| `429` | Rate limit exceeded | object |
| `500` | Internal error | object |
| `503` | Integrations API disabled | object |

### Пример успешного ответа

```json
{
  "items": [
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
  ],
  "nextCursor": null
}
```

Все ошибочные ответы используют стабильный envelope. См. [каталог ошибок](../reference/errors.md).

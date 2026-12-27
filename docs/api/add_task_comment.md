# Добавить комментарий

<span class="verb post">POST</span> <code class="endpoint">/tasks/{taskId}/comments</code>

Метод: `POST`. Путь: `/tasks/{taskId}/comments`.

Добавляет комментарий к видимой задаче от имени владельца токена.

Идентификатор операции: `add_task_comment`.

## Параметры

| Имя | Где | Тип | Обязательный | Ограничения |
| --- | --- | --- | --- | --- |
| `taskId` | path | string | да | minLength: `1`; maxLength: `128` |
| `X-Request-Id` | header | string | нет | minLength: `1`; maxLength: `128` |
| `Idempotency-Key` | header | string | да | uuid |

## JSON body

| Поле | Тип | Обязательный | Ограничения |
| --- | --- | --- | --- |
| `body` | string | да | minLength: `1`; maxLength: `10000` |

### Пример тела

```json
{
  "body": "Готово к проверке"
}
```

## Идемпотентность

`Idempotency-Key` — UUID одной логической записи. При безопасном повторе отправляйте тот же UUID и неизменённый запрос.

## Ответы

| HTTP status | Описание | Схема |
| --- | --- | --- |
| `201` | Add a task comment | object |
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
  "authorId": "example",
  "body": "Готово к проверке",
  "createdAt": "2026-12-31T12:00:00Z",
  "id": "resource_demo",
  "taskId": "task_demo"
}
```

Все ошибочные ответы используют стабильный envelope. См. [каталог ошибок](../reference/errors.md).

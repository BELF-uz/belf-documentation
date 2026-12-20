# Участники проекта

<span class="verb get">GET</span> <code class="endpoint">/projects/{projectId}/members</code>

Метод: `GET`. Путь: `/projects/{projectId}/members`.

Возвращает активных участников видимого проекта без персонального email.

Идентификатор операции: `list_project_members`.

## Параметры

| Имя | Где | Тип | Обязательный | Ограничения |
| --- | --- | --- | --- | --- |
| `projectId` | path | string | да | minLength: `1`; maxLength: `128` |
| `cursor` | query | string | нет | minLength: `1`; maxLength: `2048` |
| `limit` | query | integer | нет | minimum: `1`; maximum: `100` |
| `X-Request-Id` | header | string | нет | minLength: `1`; maxLength: `128` |

## Пагинация

Передайте возвращённый `nextCursor` как следующий `cursor`. Значение непрозрачно; не разбирайте и не изменяйте его. `null` означает конец списка.

## Ответы

| HTTP status | Описание | Схема |
| --- | --- | --- |
| `200` | List active project members | object |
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
      "displayName": "Тестовый пользователь",
      "id": "resource_demo",
      "role": "OWNER"
    }
  ],
  "nextCursor": null
}
```

Все ошибочные ответы используют стабильный envelope. См. [каталог ошибок](../reference/errors.md).

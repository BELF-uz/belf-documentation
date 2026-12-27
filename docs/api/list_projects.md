# Доступные проекты

<span class="verb get">GET</span> <code class="endpoint">/projects</code>

Метод: `GET`. Путь: `/projects`.

Возвращает проекты, в которых владелец токена является активным участником.

Идентификатор операции: `list_projects`.

## Параметры

| Имя | Где | Тип | Обязательный | Ограничения |
| --- | --- | --- | --- | --- |
| `cursor` | query | string | нет | minLength: `1`; maxLength: `2048` |
| `limit` | query | integer | нет | minimum: `1`; maximum: `100` |
| `X-Request-Id` | header | string | нет | minLength: `1`; maxLength: `128` |

## Пагинация

Передайте возвращённый `nextCursor` как следующий `cursor`. Значение непрозрачно; не разбирайте и не изменяйте его. `null` означает конец списка.

## Ответы

| HTTP status | Описание | Схема |
| --- | --- | --- |
| `200` | List accessible projects | object |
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
      "id": "resource_demo",
      "key": "BELF-42",
      "name": "Демо-проект",
      "status": "ACTIVE"
    }
  ],
  "nextCursor": null
}
```

Все ошибочные ответы используют стабильный envelope. См. [каталог ошибок](../reference/errors.md).

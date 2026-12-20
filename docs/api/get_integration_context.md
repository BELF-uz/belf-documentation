# Текущий контекст интеграции

<span class="verb get">GET</span> <code class="endpoint">/me</code>

Метод: `GET`. Путь: `/me`.

Возвращает владельца токена, организацию, действующие scopes и срок действия.

Идентификатор операции: `get_integration_context`.

## Параметры

| Имя | Где | Тип | Обязательный | Ограничения |
| --- | --- | --- | --- | --- |
| `X-Request-Id` | header | string | нет | minLength: `1`; maxLength: `128` |

## Ответы

| HTTP status | Описание | Схема |
| --- | --- | --- |
| `200` | Current integration context | object |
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
  "actorId": "actor_demo",
  "expiresAt": "2026-12-31T12:00:00Z",
  "organizationId": "org_demo",
  "scopes": [
    "projects:read"
  ]
}
```

Все ошибочные ответы используют стабильный envelope. См. [каталог ошибок](../reference/errors.md).

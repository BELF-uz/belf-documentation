# Ошибки

Любая ошибка REST API использует один envelope. `requestId` безопасно передать
поддержке; `details` присутствует только для разрешённых структурированных
деталей.

```json
{
  "error": {
    "code": "validation.invalid_request",
    "message": "The request is invalid.",
    "requestId": "request_demo",
    "details": {
      "issues": []
    }
  }
}
```

## Каталог v1

| Code | HTTP | Значение |
| --- | ---: | --- |
| `validation.invalid_request` | 400 | Параметры, header или JSON body не прошли контракт |
| `idempotency.key_required` | 400 | Для write отсутствует корректный UUID header |
| `auth.token_missing` | 401 | Bearer token отсутствует |
| `auth.token_invalid` | 401 | Формат или digest токена недействителен |
| `auth.token_expired` | 401 | Срок токена истёк |
| `auth.token_revoked` | 401 | Владелец отозвал токен |
| `integration.module_disabled` | 403 | Модуль проектов выключен для организации |
| `integration.scope_denied` | 403 | Токен не содержит нужный scope |
| `project.permission_denied` | 403 | Проектная роль не разрешает действие |
| `resource.not_found` | 404 | Ресурс отсутствует или не видим владельцу токена |
| `idempotency.key_reused` | 409 | UUID уже применён к другому request hash |
| `idempotency.in_progress` | 409 | Такой UUID сейчас выполняется; учитывайте `Retry-After` |
| `task.version_conflict` | 409 | Переданная версия задачи устарела |
| `rate_limit.exceeded` | 429 | Превышен лимит; учитывайте `Retry-After` |
| `integration.api_disabled` | 503 | integrations API выключен feature flag’ом |
| `internal.error` | 500 | Безопасная внутренняя ошибка без stack/секретов |

Не ветвите клиент по `message`: это безопасный текст для человека. Для логики
используйте стабильный `code` и HTTP status. Никогда не записывайте в лог Bearer
token или полный request/response, если он может содержать персональные данные.

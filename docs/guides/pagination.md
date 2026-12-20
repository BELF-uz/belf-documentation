# Пагинация

Списки проектов, участников и задач используют cursor pagination. Запрос может
передать `limit` от 1 до 100; значение по умолчанию — 25.

```bash
curl --fail-with-body --silent --show-error \
  -H "Authorization: Bearer $BELF_TOKEN" \
  "https://cloud.belf.uz/api/v1/projects?limit=25"
```

Ответ содержит `items` и `nextCursor`:

```json
{
  "items": [],
  "nextCursor": "opaque_cursor_value"
}
```

Если `nextCursor` не равен `null`, передайте его без разбора и изменения:

```bash
curl --fail-with-body --silent --show-error \
  -H "Authorization: Bearer $BELF_TOKEN" \
  "https://cloud.belf.uz/api/v1/projects?limit=25&cursor=opaque_cursor_value"
```

Cursor подписан и связан с типом списка, организацией и параметрами запроса. Не
используйте его для другого endpoint и не меняйте фильтр `q` между страницами.
При `nextCursor: null` список закончен. Не вычисляйте страницу из cursor и не
сохраняйте его как постоянный идентификатор.

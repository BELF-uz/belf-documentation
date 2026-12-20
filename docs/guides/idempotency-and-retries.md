# Идемпотентность и повторы

Каждый `POST` и `PATCH` integrations v1 требует `Idempotency-Key` — UUID одной
логической операции. BELF хранит успешный ответ 30 дней по паре token + key.

Для точного повтора должны совпадать endpoint, параметры и JSON body. Ниже оба
вызова используют один UUID и неизменённое тело:

```bash
BELF_PROJECT_ID="project_demo"
BELF_REQUEST_ID="10000000-0000-4000-8000-000000000001"

curl --fail-with-body --silent --show-error \
  -X POST \
  -H "Authorization: Bearer $BELF_TOKEN" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: $BELF_REQUEST_ID" \
  -d '{"title":"Идемпотентный пример"}' \
  "https://cloud.belf.uz/api/v1/projects/$BELF_PROJECT_ID/tasks"

curl --fail-with-body --silent --show-error \
  -X POST \
  -H "Authorization: Bearer $BELF_TOKEN" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: $BELF_REQUEST_ID" \
  -d '{"title":"Идемпотентный пример"}' \
  "https://cloud.belf.uz/api/v1/projects/$BELF_PROJECT_ID/tasks"
```

Второй вызов получает сохранённый status/body и не создаёт вторую задачу.

## Решение о повторе

| Ситуация | Действие |
| --- | --- |
| Timeout или обрыв до известного ответа | Повторить с тем же UUID и тем же запросом |
| `409 idempotency.in_progress` | Подождать `Retry-After`, повторить точно тот же запрос |
| `409 idempotency.key_reused` | Остановиться: UUID уже связан с другим request hash |
| `409 task.version_conflict` | Прочитать актуальную задачу, разрешить конфликт, создать новую операцию и UUID |
| `429 rate_limit.exceeded` | Подождать `Retry-After`; read можно повторить, write — только с прежним UUID |
| Новый бизнес-запрос | Сгенерировать новый UUID |

Не меняйте UUID автоматически после timeout: это превращает один неизвестный
результат в две возможные записи. Не повторяйте write новым UUID только потому,
что transport вернул 5xx. Сначала определите, мог ли SaaS принять исходный
запрос.

Postman collection создаёт UUID, только когда переменная операции пуста. Для
новой логической операции очистите соответствующую `...IdempotencyKey`
переменную; для повтора оставьте её без изменений.

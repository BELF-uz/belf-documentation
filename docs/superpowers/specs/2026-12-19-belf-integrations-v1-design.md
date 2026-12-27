# BELF Integrations v1: REST API, MCP и публичная документация

**Статус:** согласовано к планированию  
**Дата:** 2026-12-19  
**Репозитории:** `belf-saas`, `belf-mcp`, `belf-documentation`  
**Источник разобранного прототипа:** закрытый без слияния `BELF-uz/belf-saas#2`, commit `5a827ad4826577bba545097c3862c6e3bc893ebe`

## 1. Решение

Интеграции BELF v1 строятся как три независимых продукта с одной версионируемой границей:

```mermaid
flowchart LR
    Host["MCP host / CLI"] -->|"Streamable HTTP или stdio"| MCP["belf-mcp"]
    App["Внешнее приложение"] -->|"HTTPS + Bearer token"| API["belf-saas /api/v1"]
    MCP -->|"HTTPS + тот же scoped token"| API
    API --> Services["доменные services"]
    Services --> DB[("BELF DB")]
    Contract["OpenAPI 3.1 + manifest"] --> MCP
    Contract --> Docs["belf-documentation"]
```

- `belf-saas` — единственный владелец бизнес-правил, БД, токенов, REST API и исходного контракта.
- `belf-mcp` — тонкий адаптер MCP → REST. У него нет Prisma, SQL, cookie-сессий и прямого доступа к БД BELF.
- `belf-documentation` — публичный сайт документации. Он собирается из зафиксированной копии того же OpenAPI-контракта.
- Межрепозиторная граница языконезависима: HTTPS, JSON, OpenAPI и стабильные коды ошибок. Ни один потребитель не импортирует TypeScript-код из другого репозитория.

Это не перенос MCP из pull request как есть. Полезные доменные идеи из PR переносятся вручную, а его монолитная связь MCP ↔ Prisma удаляется.

## 2. Связь с Module Protocol v1

Публичный API и Module Protocol решают разные задачи, но подчиняются одному правилу: граница не зависит от языка реализации.

- Module Protocol v1 остаётся контрактом модулей BELF и допускает реализации на Rust, C#, TypeScript и других языках.
- Integrations API v1 является внешней сетевой границей для MCP и сторонних приложений.
- Для текущей версии запрещены прямые импорты исходников, общая ORM-модель и доступ одного репозитория к таблицам другого.
- Если в будущем модуль публикует внешние действия, ядро экспонирует их через стабильный контракт; MCP не обращается к модулю напрямую.

Таким образом, выбор языка для `belf-mcp`, core или отдельного модуля не меняет публичный протокол.

## 3. Цели

1. Дать пользователю безопасный API для проектов и задач.
2. Дать Codex и другим MCP-host удобные инструменты поверх этого API.
3. Управлять токенами полностью из браузера, без обязательного desktop-клиента.
4. Гарантировать изоляцию организаций, проверку модуля и прав на каждом входе.
5. Сделать повтор записи безопасным через идемпотентность.
6. Публиковать машинно-проверяемый OpenAPI, Postman collection и документацию.
7. Позволить независимо выпускать три репозитория без скрытого рассинхрона.

## 4. Не входит в v1

- Переписывание core на Rust или C#.
- Полное извлечение Projects в отдельный SDK-модуль.
- Перенос employee monitoring из текущего приложения.
- MCP resources/prompts, OAuth dynamic client registration и legacy HTTP+SSE.
- Произвольные SQL/RPC-запросы, массовые операции, файлы, сообщения и календарь.
- Совместная библиотека исходного кода между репозиториями.

Эти направления можно развивать отдельно, не ломая описанную границу.

## 5. Владение и зависимости репозиториев

### 5.1 `belf-saas`

Владеет:

- схемами входов и выходов;
- OpenAPI 3.1;
- проверкой организации, модуля, scope и проектной роли;
- жизненным циклом integration token;
- идемпотентностью и optimistic concurrency;
- доменными операциями и аудитом;
- браузерным UI управления токенами.

Не содержит MCP SDK и MCP endpoint.

### 5.2 `belf-mcp`

Владеет:

- именами, описаниями и аннотациями MCP tools;
- двумя транспортами над одной фабрикой сервера;
- преобразованием MCP-входа в REST-запрос;
- безопасным отображением REST-ошибок в `CallToolResult`;
- таймаутами, redaction и корреляцией запросов.

Не содержит Prisma schema, SQL, миграций или бизнес-правил BELF.

### 5.3 `belf-documentation`

Владеет:

- MkDocs-сайтом;
- руководствами для пользователей и разработчиков;
- опубликованными OpenAPI и Postman collection;
- проверкой ссылок, примеров и зафиксированного hash контракта.

Не определяет API самостоятельно и не генерирует несовместимые схемы вручную.

## 6. Канонический контракт и синхронизация

### 6.1 Источник истины

Канонические Zod-схемы и метаданные операций находятся в `belf-saas`. Из них детерминированно генерируются:

- `contracts/integrations-v1.openapi.json`;
- `contracts/integrations-v1.manifest.json`.

Manifest содержит минимум:

```json
{
  "contract": "belf.integrations",
  "apiMajor": 1,
  "apiVersion": "1.0.0",
  "openapiSha256": "<64 lowercase hex>",
  "generatedBy": "belf-saas"
}
```

Hash считается от канонически сериализованного OpenAPI без временных полей. Генерация не зависит от текущего git commit и даёт одинаковый результат на одинаковом исходном коде.

### 6.2 Consumer lock

`belf-mcp` и `belf-documentation` коммитят vendored-копию OpenAPI и файл `contracts/contract.lock.json`:

```json
{
  "source": "BELF-uz/belf-saas",
  "ref": "<tag-or-full-commit-sha>",
  "apiMajor": 1,
  "apiVersion": "1.0.0",
  "openapiSha256": "<64 lowercase hex>"
}
```

- `contract:sync` принимает явный ref, загружает два артефакта, проверяет hash и обновляет vendored-файлы.
- `contract:check` работает без сети и падает при несовпадении lock/hash/generated types.
- Runtime никогда не загружает схему по сети.
- Обновление контракта в каждом consumer — отдельный reviewable commit.

### 6.3 Версионирование

- Breaking change требует `/api/v2` и нового major контракта.
- В `/api/v1` разрешены только совместимые добавления: новый optional field, новый endpoint или новый документированный error code.
- Удаление поля, ужесточение enum, смена семантики, обязательного scope или статуса ответа считается breaking change.
- `info.version` меняется по SemVer; URL меняется только на major.
- Deprecated элементы сначала получают OpenAPI `deprecated`, migration note и срок поддержки; удаляются только в следующем major.

## 7. REST API v1

Базовый URL: `/api/v1`. Все ответы API имеют `Cache-Control: no-store` и `X-Request-Id`.

### 7.1 Операции

| Операция | HTTP | Path | Scope |
|---|---|---|---|
| Текущий integration context | `GET` | `/me` | любой валидный token |
| Список проектов | `GET` | `/projects` | `projects:read` |
| Участники проекта | `GET` | `/projects/{projectId}/members` | `projects:read` |
| Задачи проекта | `GET` | `/projects/{projectId}/tasks` | `tasks:read` |
| Создать задачу | `POST` | `/projects/{projectId}/tasks` | `tasks:write` |
| Изменить задачу | `PATCH` | `/tasks/{taskId}` | `tasks:write` |
| Добавить комментарий | `POST` | `/tasks/{taskId}/comments` | `comments:write` |

`GET /me` возвращает actor id, organization id, scopes и expiration, но не secret, внутренний digest или сведения о недоступных модулях.

Если global flag выключен, любой `/api/v1` endpoint, включая `/me`, отвечает `503 integration.api_disabled`. Если модуль `projects` выключен, `/me` следует общему guard-порядку и отвечает `403 integration.module_disabled`; значение `moduleAvailable: false` не возвращается. При успехе `/me` содержит только:

```json
{
  "actorId": "member-id",
  "organizationId": "organization-id",
  "scopes": ["projects:read", "tasks:read"],
  "expiresAt": "2027-01-18T12:00:00.000Z"
}
```

### 7.2 Точные схемы v1

Commit `5a827ad…` — справочный прототип, а не источник совместимости. Контракт начинается с этой спецификации.

```ts
type ProjectSummary = {
  id: string;
  key: string;
  name: string;
  status: "ACTIVE" | "ARCHIVED";
};

type ProjectMemberSummary = {
  id: string;
  displayName: string;
  role: "OWNER" | "MANAGER" | "MEMBER" | "VIEWER";
};

type Task = {
  id: string;
  projectId: string;
  number: number;
  key: string;
  title: string;
  description: string | null;
  status: "TODO" | "IN_PROGRESS" | "IN_REVIEW" | "DONE" | "BLOCKED" | "CANCELLED";
  priority: "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
  assigneeId: string | null;
  dueAt: string | null;
  version: number;
  createdAt: string;
  updatedAt: string;
};

type TaskComment = {
  id: string;
  taskId: string;
  body: string;
  authorId: string;
  createdAt: string;
};
```

Write inputs:

- create task: `title` required; `description`, `priority`, `assigneeId`, `dueAt` optional; default priority `MEDIUM`;
- update task: `version` required plus at least one of `title`, `description`, `status`, `priority`, `assigneeId`, `dueAt`;
- add comment: `body` required, trimmed length 1–10000;
- `description`, `assigneeId` and `dueAt` accept explicit `null` to clear the value;
- date-times are RFC 3339 strings with timezone and are returned normalized to UTC.

V1 intentionally does not expose email, parent/subtask, sprint, label, watcher, attachment or reporter fields.

Success statuses are fixed: list/context `200`, create task/comment `201`, update task `200`. Create/update return `Task`; comment returns `TaskComment`.

### 7.3 Pagination и поиск

- List endpoints используют `limit` (default 25, max 100) и opaque `cursor`.
- Ответ: `{ "items": [...], "nextCursor": string | null }`.
- Клиент не должен разбирать cursor.
- `GET .../tasks` принимает optional `q`; сервер ищет по title или точному task key.
- Projects сортируются по `status ASC, name ASC, id ASC`.
- Active members сортируются по `displayName ASC, id ASC`; inactive members и email не выдаются.
- Tasks сортируются по `updatedAt DESC, id ASC`.
- Opaque cursor хранит последнюю сортировочную пару и подписан server secret; испорченный или использованный с другой operation/query cursor даёт `400 validation.invalid_request`.

### 7.4 Записи, конкурентность и идемпотентность

- `POST`/`PATCH` требуют `Idempotency-Key` — UUID, связанный с намерением пользователя.
- MCP tool сохраняет поле `requestId`, но адаптер переводит его в `Idempotency-Key`.
- `PATCH /tasks/{taskId}` требует текущий положительный `version`.
- При несовпадении версии сервер возвращает `409 task.version_conflict` и актуальную версию в безопасных details.
- Один idempotency key с другим method/path/body возвращает `409 idempotency.key_reused`.
- Повтор того же завершённого запроса возвращает сохранённый status/body и `Idempotent-Replayed: true`.
- Idempotency key и доменная запись фиксируются в одной DB transaction.
- Внешние события и realtime notifications публикуются только после commit; обработчики должны допускать повтор доставки.

Полная state machine:

1. Namespace — `(tokenId, Idempotency-Key)`; normalized request hash включает operation id, path params и validated body.
2. Auth, scope и schema validation выполняются до захвата key. Ошибки не сохраняются.
3. Transaction пытается взять non-blocking PostgreSQL advisory transaction lock для namespace.
4. Если lock занят, ответ `409 idempotency.in_progress` и `Retry-After: 1`.
5. Если completed row существует с тем же hash, возвращается сохранённый 2xx status/body.
6. Если row существует с другим hash, ответ `409 idempotency.key_reused`.
7. Если row отсутствует, в той же transaction выполняется mutation и сохраняется только успешный 2xx response.
8. Любой validation/domain/internal error откатывает mutation и key; retry может выполнить запрос снова.
9. Crash до commit откатывает оба изменения; crash после commit воспроизводит сохранённый ответ.
10. Completed rows хранятся 30 дней и удаляются существующим scheduled retention job.

### 7.5 Доменные сервисы и Supabase RPC

Route не пишет Prisma напрямую. Он выполняет HTTP parsing и вызывает transport-neutral service.

```text
route -> auth/context -> validator -> integration action -> projects/task service -> transaction
```

Текущая direct Supabase архитектура сохраняется. Авторитетным mutation engine являются actor-explicit private PostgreSQL functions с префиксом модуля `projects_`:

- `private.projects_create_task_v1(organization_id, actor_id, project_id, input)`;
- `private.projects_update_task_v1(organization_id, actor_id, task_id, version, changes)`;
- `private.projects_add_task_comment_v1(organization_id, actor_id, task_id, body)`.

Новая forward-only migration выделяет эти функции из существующих `belf_workspace_*` функций. Browser RPC wrappers получают actor из Supabase session и вызывают тот же engine. Transport-neutral TypeScript service вызывает его через текущую Prisma transaction для integration API и Worker fallback. Route не реализует бизнес-правила повторно. Contract/conformance tests прогоняют одинаковые разрешённые и запрещённые сценарии через browser RPC wrapper и integration service.

## 8. Авторизация и scopes

### 8.1 Token

- Secret имеет вид `belf_int_v1_<base64url random 32 bytes>`.
- В БД хранится только SHA-256 digest и безопасный display prefix.
- Secret показывается ровно один раз при создании.
- Token привязан к `OrganizationMember`, organization и снимку `membership.tokenVersion`.
- V1 token действует 30 дней; пользователь может отозвать его раньше.
- Отзыв выставляет `revokedAt`, а не удаляет audit trail.
- `lastUsedAt` обновляется с ограничением частоты, чтобы не писать в БД на каждый вызов.
- Authorization допускается только через `Authorization: Bearer $BELF_TOKEN`; query string и cookie запрещены.

### 8.2 Набор scopes v1

- `projects:read`
- `tasks:read`
- `tasks:write`
- `comments:write`

UI предлагает два безопасных preset:

- read only: `projects:read`, `tasks:read`;
- read/write: все четыре scope.

API хранит и возвращает именно scopes, а не boolean `canWrite`. Неизвестные scopes отклоняются.

Token-management API не принимает произвольную комбинацию scope в v1. `POST /api/integration-tokens` принимает `{ name, profile: "read_only" | "read_write" }`; сервер разворачивает profile в указанные выше наборы. Это исключает бессмысленные комбинации вроде write без read, сохраняя расширяемую модель в БД и публичном API.

### 8.3 Порядок guard-ов

Каждый вход проверяется в одном порядке:

1. token существует и соответствует формату;
2. organization существует и активна;
3. membership активен и `tokenVersion` совпадает;
4. token не отозван и не истёк;
5. модуль `projects` включён для organization;
6. token имеет требуемый scope;
7. actor состоит в целевом project и его project role разрешает действие;
8. вход соответствует schema и resource version.

Ошибки чужой organization/resource не раскрывают существование объекта: возвращается `404 resource.not_found`, если caller не имеет видимости.

Project role matrix совпадает с текущим Projects поведением:

- любой active project member, включая `VIEWER`, может читать project, active members и tasks;
- `OWNER`, `MANAGER` и `MEMBER` могут создавать/изменять task и добавлять comment;
- `VIEWER` не может выполнять ни одну write operation.

Integration token строго self-owned: любой active organization member может создавать, перечислять и отзывать только собственные tokens. Organization administrators не управляют чужими tokens в v1. Project membership продолжает ограничивать доступ независимо от token profile.

### 8.4 Browser-first управление

- Экран integration tokens доступен через web-session в браузере.
- Создание и отзыв защищены существующей employee auth, CSRF/origin-политикой и проверкой membership.
- Ни UI, ни REST API не требуют desktop client proof, heartbeat или установленный monitoring client.
- Наличие/отсутствие `employee-monitoring` не влияет на работу API.

Target architecture требует `browser_enabled` для core BELF. `BELF_INTEGRATIONS_V1_ENABLED=true` вместе с production `client_only` является недопустимой конфигурацией и отклоняется при startup/deploy check. Rollout включает переключение core на `browser_enabled`; требование установленного клиента в будущем остаётся только capability guard-ом модуля `employee-monitoring`.

Self-service endpoints не входят в public OpenAPI v1, но имеют фиксированную внутреннюю схему:

- `GET /api/integration-tokens` — последние 100 собственных token records, включая revoked/expired status, без secret/digest;
- `POST /api/integration-tokens` — `{ name, profile }`, ответ `201` с record и one-time `token`;
- `DELETE /api/integration-tokens/{id}` — idempotent self-revoke, ответ `204`, чужой id не раскрывается.

## 9. Ошибки

Единый envelope:

```json
{
  "error": {
    "code": "integration.scope_denied",
    "message": "Token does not allow this operation.",
    "requestId": "req_01...",
    "details": {}
  }
}
```

- `code` стабилен и предназначен для программной обработки.
- `message` безопасен для показа, но не является контрактом логики.
- `details` optional и имеет schema для конкретного code.
- Internal exception, SQL и stack trace наружу не возвращаются.

Минимальный каталог v1:

| HTTP | Code |
|---|---|
| 400 | `validation.invalid_request` |
| 400 | `idempotency.key_required` |
| 401 | `auth.token_missing` |
| 401 | `auth.token_invalid` |
| 401 | `auth.token_expired` |
| 401 | `auth.token_revoked` |
| 403 | `integration.module_disabled` |
| 403 | `integration.scope_denied` |
| 403 | `project.permission_denied` |
| 404 | `resource.not_found` |
| 409 | `idempotency.key_reused` |
| 409 | `idempotency.in_progress` |
| 409 | `task.version_conflict` |
| 429 | `rate_limit.exceeded` |
| 503 | `integration.api_disabled` |
| 500 | `internal.error` |

`validation.invalid_request.details` содержит массив `{ path, code }` без echo секретных значений. `task.version_conflict.details` содержит только `{ currentVersion }`. `rate_limit.exceeded.details` содержит `{ retryAfterSeconds: 60 }`. Для остальных v1 codes `details` отсутствует.

## 10. Audit и наблюдаемость

- Каждый API request получает/продолжает `X-Request-Id`.
- MCP передаёт тот же request id в REST и включает его в безопасную ошибку.
- Для каждого запроса, прошедшего token authentication, audit хранит: organizationId, membershipId, tokenId, operation, resource ids, idempotency key для writes, outcome/error code, status, duration и createdAt. Попытки с отсутствующим/невалидным token учитываются только в redacted security logs/metrics, потому что безопасной actor identity ещё нет.
- Request body, comment body, token secret и Authorization header в audit/log не попадают.
- Rate limit считается по SHA-256 digest token secret, затем по IP как защитный fallback.
- Метрики: latency/error rate по operation, auth failures, scope denials, idempotent replays и upstream timeouts.

Application limit фиксирован: 120 units на token за 60 секунд. Read/context расходует 1 unit, write — 4 units, то есть не более примерно 30 writes/minute. Cloudflare Workers Rate Limiting binding использует digest token secret как key и является приблизительным per-location ограничением; это сознательно не strict global quota. При отказе ответ содержит `429`, `Retry-After: 60` и стабильный error envelope. До успешной аутентификации продолжает действовать существующий IP fallback, чтобы не позволять подбор token без ограничения.

## 11. `belf-mcp`

### 11.1 Runtime

- TypeScript ESM, поддерживаемая BELF версия Node.js.
- Официальный MCP TypeScript SDK v2, закреплённый exact version в lockfile.
- Одна `createBelfMcpServer({ apiClient })` регистрирует tools; transports не содержат бизнес-логики.
- `BelfApiClient` генерирует/проверяет типы от vendored OpenAPI и выполняет только HTTPS REST calls.

MCP SDK v2 является текущей stable line; remote server использует Streamable HTTP, local child process — stdio. Legacy HTTP+SSE не добавляется.

### 11.2 Transports

Remote:

- endpoint `/mcp`;
- stateless Streamable HTTP с JSON response mode для v1;
- `Authorization` принимается сервером и передаётся только на настроенный BELF API origin;
- `/healthz` не требует token и не обращается к данным;
- production API base URL задаётся deploy config, а не пользовательским request parameter.

Local:

- executable `belf-mcp`;
- stdio protocol использует только stdout; logs идут в stderr;
- `BELF_API_TOKEN` обязателен;
- `BELF_API_BASE_URL` имеет production default и может быть изменён для локальной разработки;
- SIGINT/SIGTERM и stdin EOF корректно закрывают transport.

Production remote deployment выполняется как Node.js container/service. Выбор конкретного провайдера не является частью протокола; Docker image и health check являются переносимым deployment artifact.

### 11.3 MCP tools v1

| Tool | REST operation | MCP hints |
|---|---|---|
| `list_projects` | list projects | read-only, idempotent |
| `list_project_members` | list members | read-only, idempotent |
| `list_tasks` | list tasks | read-only, idempotent |
| `create_task` | create task | write, idempotent with requestId |
| `update_task` | update task | write, idempotent with requestId |
| `add_task_comment` | add comment | write, idempotent with requestId |

MCP адаптер не пытается повторить write с новым `requestId`. При сетевой неопределённости он сообщает caller повторить то же намерение с тем же UUID.

## 12. `belf-documentation`

Документация v1 включает:

- quick start;
- создание/revoke token в браузере;
- authentication и scopes;
- REST endpoints;
- MCP remote setup;
- MCP stdio setup;
- idempotency и retries;
- error catalog;
- pagination и optimistic concurrency;
- security guidance;
- changelog/migration notes;
- скачивание OpenAPI и Postman collection.

MkDocs build использует vendored OpenAPI. Postman collection генерируется детерминированно из того же файла и содержит variables, но никогда реальный token. Примеры проходят schema/command smoke tests в CI.

Основной язык первой публикации — русский. Структура URL и исходные идентификаторы готовы к добавлению `/en/`; пользовательские API identifiers не переводятся.

## 13. Безопасность

- TLS обязателен для production.
- Token и Authorization header редактируются в логах и errors.
- MCP не принимает произвольный upstream URL из HTTP request.
- CORS не используется как механизм защиты bearer API.
- Ответы token-management и integration API — `no-store`.
- Secret token не возвращается list endpoint и не может быть восстановлен.
- Все resource queries включают organization/project membership predicate.
- Для каждого endpoint есть negative tests: чужая organization, token revoked/expired, module off, scope absent, project role insufficient.
- Dependency versions закреплены; CI выполняет audit без автоматического небезопасного upgrade.

## 14. Тестовая стратегия

### `belf-saas`

- unit: validators, scope matrix, error mapper, hashing, cursor и request hash;
- service: project/task operations и after-commit behavior;
- integration с disposable PostgreSQL: auth order, tenant isolation, idempotency, concurrent retry, version conflict, revoke/expiry;
- contract golden test: regenerated OpenAPI/manifest совпадают с committed artifacts;
- frontend: create/list/revoke и one-time secret, browser-only flow;
- regression: существующие browser project routes используют тот же service и не меняют поведение.

### `belf-mcp`

- unit: каждый tool формирует точный method/path/query/body/header;
- mock REST: stable errors, timeout, redaction, pagination, replay;
- contract: client operation ids существуют в locked OpenAPI;
- transport: initialize/listTools/callTool через stdio и Streamable HTTP;
- architecture: test запрещает Prisma/DB dependencies и direct `belf-saas` source imports.

### `belf-documentation`

- contract hash/lock;
- OpenAPI lint;
- deterministic Postman generation;
- MkDocs strict build;
- internal link and example validation;
- smoke test downloaded artifacts.

## 15. Rollout и rollback

1. В `belf-saas` добавить domain service refactor без изменения UI behavior.
2. Добавить schema/migration и API под disabled-by-default `BELF_INTEGRATIONS_V1_ENABLED`; deploy check запрещает сочетание enabled flag с production `client_only`.
3. Добавить browser token UI и включить feature в staging.
4. Опубликовать contract `1.0.0` и tag/ref.
5. Синхронизировать `belf-mcp`, проверить оба транспорта в staging.
6. Синхронизировать и опубликовать `belf-documentation`.
7. Включить API production после smoke/tenant tests.

Rollback:

- feature flag выключает создание token и вызовы API, не удаляя данные;
- schema changes только forward-compatible;
- уже созданные tokens становятся неработоспособными при выключенном flag;
- MCP и docs могут быть откатаны независимо, поскольку locked contract остаётся доступным;
- никакой rollback не требует включения desktop client.

## 16. Перенос из PR #2

Переносится вручную:

- шесть операций и их пользовательская семантика;
- hashed/expiring/revocable tokens;
- идея идемпотентных writes;
- выделение `taskWrites`/domain service и after-commit notifications;
- tenant/module/role negative tests;
- OpenAPI, Postman и MkDocs как продукты.

Не переносится:

- MCP endpoint внутри `belf-saas`;
- прямой MCP → Prisma доступ;
- boolean `canWrite`;
- общий процесс и dependency graph SaaS/MCP/docs;
- error responses только с `message`;
- незафиксированная генерация документации из внутренних server modules.

PR закрыт без merge; source commit сохраняется только как справочный материал.

## 17. Критерии готовности v1

- Все семь REST endpoints опубликованы и соответствуют OpenAPI hash.
- Ни один integration endpoint не зависит от desktop client.
- Все guards выполняются в зафиксированном порядке и покрыты negative tests.
- Повтор write с тем же key безопасен, а конфликт key/version стабилен.
- `belf-mcp` работает через Streamable HTTP и stdio, не имеет DB dependencies.
- MCP tool calls проходят только через `/api/v1`.
- Docs, OpenAPI и Postman публикуются из одного locked contract.
- Все три CI зелёные, а cross-repo contract hashes совпадают.

## 18. Внешние технические ссылки

- MCP TypeScript SDK v2: <https://ts.sdk.modelcontextprotocol.io/v2/>
- MCP stdio serving: <https://ts.sdk.modelcontextprotocol.io/v2/serving/stdio>
- MCP TypeScript SDK repository: <https://github.com/modelcontextprotocol/typescript-sdk>


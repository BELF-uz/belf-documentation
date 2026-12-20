# История изменений

## 1.0.0 — 2026-12-19

Первый зафиксированный выпуск BELF integrations:

- REST API: семь операций для контекста, проектов, участников, задач и
  комментариев;
- MCP: шесть tools через remote Streamable HTTP и local stdio;
- self-owned tokens с профилями `read_only` / `read_write`;
- cursor pagination, optimistic task version и обязательная идемпотентность;
- downloadable OpenAPI и Postman collection.

Release evidence:

- `belf-saas`: `864e89dbb65fdd115f33d2ab42d5f15ce9f0cf59`
- API version: `1.0.0`
- OpenAPI SHA-256:
  `d8ef2b416a1f9a6c350a2d6c3f3dd4da474f09224e6f721ded3781d86fe5703e`

Документация и consumers обязаны сверять все три значения; ссылка на branch или
короткий SHA не является release lock.

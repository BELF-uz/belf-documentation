# BELF SaaS Integrations v1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Добавить в `belf-saas` browser-first управление scoped integration tokens и стабильный `/api/v1` для проектов и задач без MCP/DB-связи с другими репозиториями.

**Architecture:** Zod-описание операций в SaaS генерирует OpenAPI 3.1 и manifest. Public routes проходят token → organization → membership → module → scope → project role guards и вызывают transport-neutral services; mutations сходятся с browser RPC на actor-explicit PostgreSQL functions. Идемпотентность, audit и rate limit принадлежат SaaS.

**Tech Stack:** Node.js 22.12–25, TypeScript 7.0.2, Express 5.3, Zod 4.6.7, Prisma 7.10.1, PostgreSQL/Supabase, React 19.3, Cloudflare Workers/Wrangler 4.166.

**Spec:** `docs/superpowers/specs/2026-12-19-belf-integrations-v1-design.md` в `BELF-uz/belf-documentation` (design commit `ebc088ceb91e3c900d1b5df407397164d884e09c`).

## Global Constraints

- Рабочая ветка: `codex/integrations-v1`, основание `belf-saas@f46db7f6e908a20e9cb932c0501928f1a4755bf2`, worktree `/home/aledon/.codex/worktrees/integrations-v1/belf-saas`.
- Public API base path — `/api/v1`; MCP SDK и MCP endpoint в этот репозиторий не добавляются.
- Межрепозиторная граница — только HTTPS/JSON/OpenAPI; никаких импортов исходников из `belf-mcp` или `belf-documentation`.
- Core BELF работает в браузере; integration flow не требует desktop proof, heartbeat или monitoring client.
- `BELF_INTEGRATIONS_V1_ENABLED=true` несовместим с production `BELF_ACCESS_MODE=client_only`.
- Token secret: `belf_int_v1_` + 32 random bytes base64url; хранится только SHA-256 digest, срок 30 дней, показ один раз.
- Scopes: `projects:read`, `tasks:read`, `tasks:write`, `comments:write`; management API принимает только profiles `read_only`/`read_write`.
- Guard order: token → active organization → active membership/tokenVersion → active token → `projects` module → scope → project role → schema/version.
- Project roles: любой active member читает; `VIEWER` не создаёт/изменяет/comment; остальные три роли пишут.
- Write endpoints требуют UUID `Idempotency-Key`; completed responses хранятся 30 дней; advisory lock collision даёт `409` + `Retry-After: 1`.
- Все error responses используют `{ error: { code, message, requestId, details? } }`; secret/body/SQL/stack не логируются.
- Rate limit: 120 units/token/60s, read=1, write=4; `429` содержит `Retry-After: 60`.
- Prisma и Supabase migrations только forward; не редактировать уже применённые migration files.
- Contract artifacts детерминированы и коммитятся в `contracts/`; runtime не генерирует и не загружает их.

## Review Focus

- Два параллельных write с одним key: один commit, второй получает `idempotency.in_progress` либо replay, но не второй side effect (Task 4).
- Token другого tenant и resource id другого tenant: одинаковый безопасный `resource.not_found`, без утечки существования (Tasks 3–4).
- `VIEWER` с write profile: token scope не обходит project role (Task 4).
- Config `integrations=true + client_only`: boot/deploy check падает до публикации Worker (Task 7).
- Cursor, созданный для другой operation/query или с изменённой подписью: `validation.invalid_request`, не SQL error (Task 3).

---

## File Map

### Contract and generated artifacts

- `backend/src/integrations/contract.ts` — operation metadata, Zod input/output schemas, scope mapping.
- `backend/src/integrations/openapi.ts` — deterministic OpenAPI 3.1/manifest builders using `z.toJSONSchema`.
- `backend/scripts/generateIntegrationContract.ts` — write/check CLI for artifacts.
- `contracts/integrations-v1.openapi.json` — generated public contract.
- `contracts/integrations-v1.manifest.json` — version/hash manifest.

### Persistence and domain execution

- `backend/prisma/models/integrations.prisma` — token, completed idempotency response and audit models.
- `backend/prisma/migrations/20261219090000_integrations_v1/migration.sql` — tables/indexes/enums.
- `supabase/migrations/20261219091000_projects_integration_commands.sql` — actor-explicit `private.projects_*_v1` functions and browser wrappers.
- `backend/src/services/projectTaskCommands.ts` — Express-independent command interface and Prisma SQL adapter.

### Public integration API

- `backend/src/integrations/errors.ts` — stable codes/envelope/Express error mapping.
- `backend/src/integrations/token.ts` — token parse/hash/create/status helpers.
- `backend/src/integrations/authenticate.ts` — integration-token guard chain.
- `backend/src/integrations/cursor.ts` — signed operation/query-bound opaque cursor.
- `backend/src/integrations/idempotency.ts` — advisory-lock transaction/replay state machine.
- `backend/src/integrations/rateLimit.ts` — pure token-digest key/weight/error helpers used by Worker.
- `backend/src/integrations/actions.ts` — seven API operations over Prisma and task commands.
- `backend/src/integrations/publicRouter.ts` — `/api/v1` transport adapter.
- `backend/src/integrations/tokenRouter.ts` — browser self-service token routes.

### Browser and deployment

- `frontend/src/pages/account/IntegrationsTab.jsx` — token list/create/revoke UI.
- `frontend/src/integrationTokens.js` — testable API/controller helpers.
- `frontend/src/pages/account/AccountPage.jsx`, `frontend/src/App.jsx`, `frontend/src/pages/account/account.css` — integrations tab wiring.
- `backend/src/config.ts`, `backend/src/index.ts`, `deploy/cloudflare/worker.ts`, `wrangler.jsonc` — flag, routes, retention, weighted limiter.

## Task 1: Canonical contract and deterministic artifacts

**Files:**
- Create: `backend/src/integrations/contract.ts`
- Create: `backend/src/integrations/openapi.ts`
- Create: `backend/scripts/generateIntegrationContract.ts`
- Create: `backend/src/integrations/__tests__/contract.test.ts`
- Create: `contracts/integrations-v1.openapi.json`
- Create: `contracts/integrations-v1.manifest.json`
- Modify: `backend/package.json`
- Modify: `package.json`

**Interfaces:**
- Produces: `IntegrationOperation`, `IntegrationOperationName`, `integrationOperations`, `scopeProfiles`, `buildIntegrationsOpenApi(): object`, `buildContractManifest(openapi): ContractManifest`.
- Produces scripts: `npm run contract:generate`, `npm run contract:check`.
- Consumes: only Zod 4 built-in `z.toJSONSchema`; add no OpenAPI generator dependency.

- [ ] **Step 1: Write failing contract tests**

Assert all seven paths/operationIds, exact Task fields, active-member schema without email, profiles/scopes, 200/201 statuses, required `Idempotency-Key`, shared error envelope, and identical SHA across two generations.

```ts
test("publishes only the integrations v1 surface", () => {
  const api = buildIntegrationsOpenApi();
  assert.deepEqual(Object.keys(api.paths).sort(), EXPECTED_PATHS);
  assert.equal(JSON.stringify(api).includes('"email"'), false);
});
```

- [ ] **Step 2: Run the focused test and confirm RED**

Run: `npm --prefix backend test -- --test-name-pattern="integrations v1 surface|contract hash"`
Expected: FAIL because `contract.ts`/`openapi.ts` do not exist.

- [ ] **Step 3: Implement contract metadata and schemas**

Use the exact types/fields/limits from spec §§7–9. Keep HTTP path metadata separate from Express; define public `requestSchema`, `responseSchema`, method, path, success status, required scope and MCP operation id for every operation.

- [ ] **Step 4: Implement deterministic OpenAPI/manifest builders and CLI**

`buildContractManifest` canonicalizes recursively sorted JSON, hashes the OpenAPI bytes with SHA-256, and emits `{ contract, apiMajor: 1, apiVersion: "1.0.0", openapiSha256, generatedBy: "belf-saas" }`. `--check` compares bytes without writing.

- [ ] **Step 5: Generate artifacts and verify GREEN**

Run: `npm run contract:generate && npm --prefix backend test -- --test-name-pattern="integrations v1 surface|contract hash" && npm run contract:check`
Expected: contract tests PASS; check reports no diff.

- [ ] **Step 6: Commit**

```bash
git add backend/src/integrations backend/scripts backend/package.json package.json contracts
git commit -m "feat(api): define integrations v1 contract"
```

## Task 2: Persistence and one authoritative mutation engine

**Files:**
- Create: `backend/prisma/models/integrations.prisma`
- Create: `backend/prisma/migrations/20261219090000_integrations_v1/migration.sql`
- Create: `supabase/migrations/20261219091000_projects_integration_commands.sql`
- Create: `supabase/tests/projectsIntegrationCommands.test.mjs`
- Create: `backend/src/services/projectTaskCommands.ts`
- Create: `backend/src/__tests__/projectTaskCommands.test.ts`
- Modify: `backend/prisma/models/core.prisma` (relations only)
- Modify: `backend/src/routes/platformWorkspace.ts`

**Interfaces:**
- Produces Prisma models `IntegrationToken`, `IntegrationResponse`, `IntegrationAuditEvent`.
- Produces SQL functions `private.projects_create_task_v1`, `private.projects_update_task_v1`, `private.projects_add_task_comment_v1` with explicit organization/actor parameters.
- Produces `ProjectTaskCommandService` with `createTask`, `updateTask`, `addComment`; each accepts a Prisma transaction and returns canonical contract output plus `afterCommit` callbacks.
- Browser public RPC wrappers and Worker fallback consume the same SQL functions.

- [ ] **Step 1: Write failing database tests**

In PGlite seed two organizations and four project roles. Assert allowed OWNER/MANAGER/MEMBER commands, denied VIEWER writes, foreign-organization 404 semantics, invalid assignee, version conflict, audit rows and notifications. Call both authenticated browser wrapper and explicit-actor private function for the same case matrix.

- [ ] **Step 2: Run database tests and confirm RED**

Run: `node --test supabase/tests/projectsIntegrationCommands.test.mjs`
Expected: FAIL because new migration/functions are absent.

- [ ] **Step 3: Add Prisma models and forward migration**

`IntegrationToken` includes id, membershipId, tokenVersion, digest unique, displayPrefix, name, scopes string array, createdAt, expiresAt, revokedAt, lastUsedAt. `IntegrationResponse` primary key is `(tokenId,key)` and stores requestHash, statusCode, response JSON, createdAt. `IntegrationAuditEvent` stores only IDs/operation/outcome/status/duration/errorCode/timestamp; no bodies or secret.

- [ ] **Step 4: Add actor-explicit SQL functions and compatibility wrappers**

Extract current task create/update logic into the three `projects_*_v1` functions. Existing `belf_workspace_create_task` and `belf_workspace_update_task` derive the current member then delegate. Add comment wrapper. Revoke direct execute from `PUBLIC`, `anon`, `authenticated`, `service_role`; browser reaches them only through approved public wrappers, backend through database-owner Prisma connection.

- [ ] **Step 5: Implement `ProjectTaskCommandService` and refactor Worker fallback**

Expose factory `createProjectTaskCommandService({ prisma }): ProjectTaskCommandService`. Route code passes validated values and never contains Prisma mutation logic. Run returned realtime effects only after transaction commit.

- [ ] **Step 6: Run focused checks and confirm GREEN**

Run: `npm --prefix backend run prisma:validate && node --test supabase/tests/projectsIntegrationCommands.test.mjs && npm --prefix backend test -- --test-name-pattern="project task command service"`
Expected: all PASS.

- [ ] **Step 7: Commit**

```bash
git add backend/prisma backend/src/services/projectTaskCommands.ts backend/src/routes/platformWorkspace.ts backend/src/__tests__/projectTaskCommands.test.ts supabase
git commit -m "refactor(projects): share task command engine"
```

## Task 3: Auth, errors and signed cursors

**Files:**
- Create: `backend/src/integrations/errors.ts`
- Create: `backend/src/integrations/token.ts`
- Create: `backend/src/integrations/authenticate.ts`
- Create: `backend/src/integrations/cursor.ts`
- Create: `backend/src/integrations/__tests__/security.test.ts`

**Interfaces:**
- Produces `IntegrationError(code, status, safeMessage, details?, headers?)`.
- Produces `integrationErrorBody(error, requestId): IntegrationErrorEnvelope`.
- Produces `createIntegrationSecret(randomBytes?): { secret, digest, displayPrefix }` and `hashIntegrationSecret(secret): string`.
- Produces `authenticateIntegration(req, deps): Promise<IntegrationAccess>` where access is `{ tokenId, actorId, organizationId, scopes, expiresAt }`.
- Produces `encodeCursor(payload, secret)` and `decodeCursor(cursor, expectedOperation, expectedQueryHash, secret)`.

- [ ] **Step 1: Write failing security tests**

Cover malformed/missing token, inactive organization, inactive membership, tokenVersion mismatch, revoked/expired token, module off, scope absent, safe token prefix, tampered cursor and cursor bound to another operation/query. Assert guard dependency calls occur in the specified order.

- [ ] **Step 2: Run tests and confirm RED**

Run: `npm --prefix backend test -- --test-name-pattern="integration security"`
Expected: FAIL because helpers are absent.

- [ ] **Step 3: Implement error/token primitives**

Parse exactly `Bearer belf_int_v1_<43 base64url chars>`, compare only digest lookups, never include raw authorization in errors/logs, and map every spec code to its fixed HTTP status.

- [ ] **Step 4: Implement injectable authentication chain**

The factory accepts `findTokenByDigest`, `organizationHasModule` and `now` dependencies. Update `lastUsedAt` at most once per 5 minutes using a non-blocking update after successful auth.

- [ ] **Step 5: Implement operation/query-bound cursors**

Use HMAC-SHA256 with `config.jwtSecret` and domain string `belf-integration-cursor-v1`; payload contains `v:1`, operation, queryHash and sort tuple. Reject bad version/shape/signature before use.

- [ ] **Step 6: Run tests and confirm GREEN**

Run: `npm --prefix backend test -- --test-name-pattern="integration security"`
Expected: PASS with no secret in captured log/error strings.

- [ ] **Step 7: Commit**

```bash
git add backend/src/integrations
git commit -m "feat(api): secure integration access"
```

## Task 4: Idempotent project actions and `/api/v1` router

**Files:**
- Create: `backend/src/integrations/idempotency.ts`
- Create: `backend/src/integrations/actions.ts`
- Create: `backend/src/integrations/publicRouter.ts`
- Create: `backend/src/integrations/__tests__/actions.test.ts`
- Create: `backend/src/integrations/__tests__/publicRouter.test.ts`
- Modify: `backend/src/index.ts`

**Interfaces:**
- Consumes: Task 1 operation schemas; Task 2 `ProjectTaskCommandService`; Task 3 `IntegrationAccess`, cursors and errors.
- Produces `withIntegrationIdempotency(tx, input, execute): Promise<StoredHttpResult>` implementing the ten-state algorithm from spec §7.4.
- Produces `createIntegrationActions(deps).execute(name, raw, access, requestMeta)`.
- Produces `createPublicIntegrationRouter(deps): Router` mounted once at `/api/v1`.

- [ ] **Step 1: Write failing action tests**

Assert exact projections/order/pagination, no member email, exact-key/title search, hidden foreign resources, VIEWER denial, assignee validation, current-version conflict, audit success/failure rows and after-commit callbacks. Add two concurrent same-key calls and same-key/different-body calls.

- [ ] **Step 2: Run action tests and confirm RED**

Run: `npm --prefix backend test -- --test-name-pattern="integration actions|integration idempotency"`
Expected: FAIL because actions/idempotency do not exist.

- [ ] **Step 3: Implement reads and canonical projections**

Use tenant/project membership predicates in every query. Paginate with `limit + 1`, emit signed cursors, and map DB rows to only the contract fields.

- [ ] **Step 4: Implement transactional writes and idempotency**

Hash canonical validated inputs, use `pg_try_advisory_xact_lock` derived from `(tokenId,key)`, store only successful response in the same transaction, and execute returned callbacks after commit. Add retention delete helper `deleteIntegrationResponsesBefore(date)`.

For every request that passed token authentication, append an audit row in a `finally` path with only safe metadata, status/outcome/duration/error code and resource IDs. Invalid/missing token attempts go only to redacted metrics/logs.

- [ ] **Step 5: Write failing HTTP adapter tests**

For every endpoint assert method/path/query/body merge, schema errors, success status, `Cache-Control: no-store`, `X-Request-Id`, `WWW-Authenticate` on 401, `Idempotent-Replayed`, `Retry-After`, unknown route envelope and disabled/module-off behavior. Assert CORS accepts `Idempotency-Key`/`X-Request-Id` and exposes `X-Request-Id`, `Idempotent-Replayed`, `Retry-After`.

- [ ] **Step 6: Implement and mount the public router**

Generate route registration from `integrationOperations`; do not duplicate path lists. Accept/generate safe `X-Request-Id`, require header idempotency on writes, pass only validated data to actions, and extend the central CORS header lists for the public contract headers.

- [ ] **Step 7: Run focused tests and confirm GREEN**

Run: `npm --prefix backend test -- --test-name-pattern="integration actions|integration idempotency|public integration router"`
Expected: all PASS.

- [ ] **Step 8: Commit**

```bash
git add backend/src/integrations backend/src/index.ts
git commit -m "feat(api): expose idempotent projects v1"
```

## Task 5: Browser self-service token API

**Files:**
- Create: `backend/src/integrations/tokenRouter.ts`
- Create: `backend/src/integrations/__tests__/tokenRouter.test.ts`
- Modify: `backend/src/index.ts`

**Interfaces:**
- Consumes: `scopeProfiles`, token helpers, Prisma models and existing browser employee auth/CSRF flow.
- Produces `createIntegrationTokenRouter(deps): Router` mounted at `/api/integration-tokens`.
- Endpoints: list own latest 100, create own token from profile, idempotent revoke own token.

- [ ] **Step 1: Write failing route tests**

Assert one-time secret, digest-only persistence, exact 30-day expiry, profile expansion, list without digest/secret, revoked/expired status, `no-store`, self-only isolation, active membership, module off, unknown profile, security-audit create/revoke entries, and delete of own/foreign/missing IDs without existence leak.

- [ ] **Step 2: Run tests and confirm RED**

Run: `npm --prefix backend test -- --test-name-pattern="integration token router"`
Expected: FAIL because router is absent.

- [ ] **Step 3: Implement self-service router**

Reuse browser employee auth and current CSRF/origin behavior under `browser_enabled`. Require active `projects` module on create; list/revoke remain available so users can inspect/revoke after module disable. Return secret only from successful create.

- [ ] **Step 4: Run tests and confirm GREEN**

Run: `npm --prefix backend test -- --test-name-pattern="integration token router"`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/src/integrations/tokenRouter.ts backend/src/integrations/__tests__/tokenRouter.test.ts backend/src/index.ts
git commit -m "feat(api): manage integration tokens"
```

## Task 6: Browser integrations UI

**Files:**
- Create: `frontend/src/integrationTokens.js`
- Create: `frontend/src/integrationTokens.test.js`
- Create: `frontend/src/pages/account/IntegrationsTab.jsx`
- Modify: `frontend/src/pages/account/AccountPage.jsx`
- Modify: `frontend/src/pages/account/account.css`
- Modify: `frontend/src/App.jsx`

**Interfaces:**
- Produces `createIntegrationTokenClient(requestApi)` with `list()`, `create({name,profile})`, `revoke(id)`.
- Produces pure `integrationTokenStatus(record, now)` and controller transition helpers tested without a DOM library.
- Adds `/account/integrations` and tab label `Интеграции`.

- [ ] **Step 1: Write failing client/controller tests**

Assert exact HTTP calls, profiles, active/revoked/expired status, secret exists only in the create-result state, close clears it, copy never persists it, and refetch after revoke.

- [ ] **Step 2: Run test and confirm RED**

Run: `npm --prefix frontend test -- --test-name-pattern="integration tokens"`
Expected: FAIL because client/controller do not exist.

- [ ] **Step 3: Implement client/controller helpers**

All network calls go through `requestApi`; no raw `fetch`, localStorage, sessionStorage or analytics receives a secret.

- [ ] **Step 4: Implement the Account integrations tab**

Render name/profile form, latest records, status/expiry/scopes, revoke confirmation and one-time reveal modal. Clear secret on modal close, route change and unmount. Use existing `Panel`, `DataTable`, `Modal`, `Notice`, `Button` and design tokens.

- [ ] **Step 5: Wire route/tab and verify GREEN**

Run: `npm --prefix frontend test -- --test-name-pattern="integration tokens" && npm --prefix frontend run lint && npm --prefix frontend run build`
Expected: tests, lint and build PASS.

- [ ] **Step 6: Commit**

```bash
git add frontend/src/integrationTokens.js frontend/src/integrationTokens.test.js frontend/src/pages/account frontend/src/App.jsx
git commit -m "feat(web): add integration token settings"
```

## Task 7: Feature flag, Cloudflare rate limit and retention

**Files:**
- Modify: `backend/src/config.ts`
- Modify: `backend/src/index.ts`
- Modify: `backend/src/__tests__/clientAccessServices.test.ts`
- Create: `backend/src/integrations/rateLimit.ts`
- Modify: `frontend/src/clientAccess.test.js`
- Modify: `deploy/cloudflare/worker.ts`
- Modify: `deploy/cloudflare/tsconfig.json` if binding types require it
- Modify: `wrangler.jsonc`
- Modify: `.github/workflows/deploy-cloudflare.yml`
- Create: `backend/src/integrations/__tests__/runtime.test.ts`

**Interfaces:**
- Produces `config.integrationsV1Enabled: boolean` and pure `validateIntegrationRuntimeConfig`.
- Produces Worker binding `INTEGRATION_RATE_LIMITER` (`limit:120`, `period:60`) with delta 1/4.
- Existing scheduled maintenance consumes `deleteIntegrationResponsesBefore(now - 30 days)`.

- [ ] **Step 1: Write failing runtime tests**

Assert default flag false, invalid production `enabled + client_only`, accepted `enabled + browser_enabled`, browser session works without a client channel in `browser_enabled`, weighted read/write limiter calls, stable 429 envelope/header, token-digest key without raw token, and 30-day retention cutoff.

- [ ] **Step 2: Run tests and confirm RED**

Run: `npm --prefix backend test -- --test-name-pattern="integration runtime" && npm --prefix frontend test -- --test-name-pattern="browser enabled"`
Expected: FAIL because config/binding behavior is absent.

- [ ] **Step 3: Implement config validation and retention hook**

Mount routes regardless of flag but make middleware return `integration.api_disabled` when false. Validate the forbidden production combination at config load and deployment preflight. Switch committed `BELF_ACCESS_MODE` to `browser_enabled`; keep integrations flag false until rollout.

- [ ] **Step 4: Implement Worker weighted limiting**

Apply only to `/api/v1`, parse the exact token shape and key by SHA-256 token secret, use delta 4 for POST/PATCH and 1 for GET, preserve existing unauthenticated API limiter, and return `X-Request-Id`, `Cache-Control: no-store`, `Retry-After: 60`. Keep parsing/weight/envelope logic in `backend/src/integrations/rateLimit.ts` so Node tests do not import the Worker runtime.

- [ ] **Step 5: Run runtime and deploy checks**

Run: `npm --prefix backend test -- --test-name-pattern="integration runtime" && npm --prefix frontend test -- --test-name-pattern="browser enabled" && npm run check:worker && npm run deploy:cloudflare:dry-run`
Expected: PASS; dry run includes `INTEGRATION_RATE_LIMITER` and no MCP dependency.

- [ ] **Step 6: Commit**

```bash
git add backend/src/config.ts backend/src/index.ts backend/src/integrations backend/src/__tests__ frontend/src/clientAccess.test.js deploy wrangler.jsonc .github/workflows/deploy-cloudflare.yml
git commit -m "feat(api): operate integrations v1 safely"
```

## Task 8: Full regression and release handoff

**Files:**
- Create: `docs/external/integrations-v1-release.md`
- Modify: `docs/external/deployment.md`
- Modify: `README.md` only for commands/links

**Interfaces:**
- Produces release note containing contract version/hash, feature flag order, migration order, smoke calls, rollback and the source PR SHA.
- Produces a SaaS commit SHA that consumer lock files can pin.

- [ ] **Step 1: Add a release checklist and smoke script examples**

Document Prisma migration → Supabase migration → Worker deploy → browser token create → `/api/v1/me` → read → idempotent write replay. State that `belf-mcp` and docs sync only after this commit.

- [ ] **Step 2: Run complete verification**

Run: `npm run check && npm run build && npm run contract:check && git diff --exit-code -- contracts`
Expected: all commands exit 0 and generated artifacts are clean.

- [ ] **Step 3: Verify architecture boundaries**

Run: `rg -n "@modelcontextprotocol|McpServer|StreamableHTTP|Stdio" backend frontend contracts`
Expected: no matches.

- [ ] **Step 4: Record final contract hash and commit**

```bash
git add docs README.md contracts
git commit -m "docs(api): prepare integrations v1 release"
```

- [ ] **Step 5: Capture consumer inputs**

Run: `git rev-parse HEAD && node -e "const m=require('./contracts/integrations-v1.manifest.json'); console.log(m.apiVersion,m.openapiSha256)"`
Expected: full SaaS commit SHA, `1.0.0`, 64 lowercase hex hash. Pass these exact values to the MCP and documentation plans.


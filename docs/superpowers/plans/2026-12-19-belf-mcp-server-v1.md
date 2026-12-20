# BELF MCP Server v1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Создать в `belf-mcp` отдельный MCP-сервис с Streamable HTTP и stdio, который выполняет шесть BELF tools исключительно через зафиксированный REST API v1.

**Architecture:** Одна async factory аутентифицирует token через `/api/v1/me`, создаёт typed REST client и регистрирует разрешённые tools. Remote и local entrypoints подключают разные MCP transports к той же factory; ни один слой не знает Prisma/SQL. OpenAPI vendored и защищён lock/hash, поэтому сборка и runtime не зависят от сети или исходников SaaS.

**Tech Stack:** Node.js 22.12–25, TypeScript 7.0.2 ESM, `@modelcontextprotocol/server` 2.6.0, `@modelcontextprotocol/node` 2.1.3, `@modelcontextprotocol/client` 2.6.0 (tests), Zod 4.6.7, `openapi-typescript` 7.13.0, native `node:http`, Docker.

**Spec:** `docs/superpowers/specs/2026-12-19-belf-integrations-v1-design.md` в `BELF-uz/belf-documentation` (design commit `ebc088ceb91e3c900d1b5df407397164d884e09c`).

## Global Constraints

- Рабочая ветка: `codex/integrations-v1`; пустой repo сначала получает локальный empty root commit на `main`, затем worktree `/home/aledon/.codex/worktrees/integrations-v1/belf-mcp`.
- SaaS prerequisite: использовать exact commit/hash, полученные в Task 8 плана `belf-saas`; placeholder ref/hash запрещены.
- MCP не имеет Prisma, PostgreSQL, Supabase, SQL migrations, cookie auth или импортов из `belf-saas`.
- Runtime обращается только к `/api/v1`; production default — `https://cloud.belf.uz/api/v1`.
- Remote endpoint — `/mcp`, stateless Streamable HTTP JSON mode; legacy HTTP+SSE не реализуется.
- Local executable — `belf-mcp`, transport stdio; stdout содержит только MCP protocol frames, logs только stderr.
- Token берётся из remote `Authorization: Bearer $BELF_TOKEN` или local `BELF_API_TOKEN`; не передаётся в URL/CLI args/logs.
- Upstream base URL не принимается из remote request; production URL обязан быть HTTPS, redirects запрещены.
- Write tools передают tool `requestId` как REST `Idempotency-Key` и никогда не ретраят write с новым UUID.
- Exact pinned dependency versions и committed `package-lock.json`; публикация npm/docker registry не входит в план.
- Contract and generated types are committed; runtime не скачивает OpenAPI.
- Таймаут upstream по умолчанию 10 секунд; request body remote MCP не более 1 MiB.
- Health endpoint не требует token и не обращается к SaaS/БД.
- Production `MCP_PUBLIC_ORIGIN` по умолчанию `https://mcp.belf.uz`; Host обязан совпадать с ним. Запрос без `Origin` разрешён для native MCP clients, а присутствующий `Origin` обязан входить в explicit `MCP_ALLOWED_ORIGINS`.

## Review Focus

- Upstream redirect на другой origin: Authorization не пересылается, call завершается безопасной ошибкой (Task 2).
- Два write retry с одним requestId после timeout: оба используют один Idempotency-Key, адаптер не генерирует новый (Tasks 2–3).
- Невалидный/истёкший token: HTTP не открывает MCP session; stdio завершает процесс без secret в stderr (Tasks 4–5).
- Любая запись в stdout до/между stdio JSON-RPC frames: regression test обнаруживает загрязнение protocol stream (Task 4).
- Locked OpenAPI изменён без regeneration: CI падает до tests/build (Tasks 1 и 6).

---

## File Map

- `contracts/integrations-v1.openapi.json`, `contracts/integrations-v1.manifest.json`, `contracts/contract.lock.json` — vendored SaaS contract.
- `scripts/sync-contract.mjs`, `scripts/check-contract.mjs` — explicit sync и offline integrity/type checks.
- `src/generated/openapi.d.ts` — generated compile-time API types.
- `src/config.ts` — validated local/remote runtime config and safe errors.
- `src/api/client.ts`, `src/api/errors.ts` — typed REST adapter.
- `src/tools/definitions.ts`, `src/tools/handlers.ts` — MCP schemas/metadata and REST mapping.
- `src/server.ts` — `createBelfMcpServer` factory.
- `src/stdio.ts` — local executable.
- `src/http.ts` — remote `node:http` service, `/mcp`, `/healthz`.
- `test/` — contract, API, tools, transports, security and architecture tests.
- `Dockerfile`, `.dockerignore`, `.github/workflows/ci.yml` — portable build/deploy artifact and CI.

## Task 1: Repository scaffold and locked contract

**Files:**
- Create: `package.json`
- Create: `package-lock.json`
- Create: `tsconfig.json`
- Create: `.gitignore`
- Create: `contracts/integrations-v1.openapi.json`
- Create: `contracts/integrations-v1.manifest.json`
- Create: `contracts/contract.lock.json`
- Create: `scripts/sync-contract.mjs`
- Create: `scripts/check-contract.mjs`
- Create: `src/generated/openapi.d.ts`
- Create: `test/contract.test.ts`

**Interfaces:**
- Produces CLI `node scripts/sync-contract.mjs --source-dir <saas-checkout> --ref <full-sha>`; GitHub download mode is `--repo BELF-uz/belf-saas --ref <full-sha>`.
- Produces `npm run contract:sync`, `contract:types`, `contract:check`, `typecheck`, `test`, `build`, `check`.
- Produces TypeScript `paths` from OpenAPI and lock `{ source, ref, apiMajor, apiVersion, openapiSha256 }`.

- [ ] **Step 1: Initialize the package manifest with exact versions**

Set ESM, engines `>=22.12.0 <26`, bin `belf-mcp: dist/stdio.js`; pin runtime packages `@modelcontextprotocol/server@2.6.0`, `@modelcontextprotocol/node@2.1.3`, `zod@4.6.7`; pin test/build packages `@modelcontextprotocol/client@2.6.0`, `@types/node@26.6.6`, `openapi-typescript@7.13.0`, `tsx@4.23.15`, `typescript@7.0.2`.

- [ ] **Step 2: Write failing contract integrity tests**

Assert full 40-char source ref, manifest/lock version equality, recomputed SHA equality, all six MCP operationIds plus `/me`, and generated declaration references every operation.

```ts
test("pins one verified SaaS contract", async () => {
  assert.match(lock.ref, /^[0-9a-f]{40}$/);
  assert.equal(await sha256(openapi), lock.openapiSha256);
  assert.equal(lock.openapiSha256, manifest.openapiSha256);
});
```

- [ ] **Step 3: Run the test and confirm RED**

Run: `npm test -- --test-name-pattern="verified SaaS contract"`
Expected: FAIL because sync/check files and artifacts do not exist.

- [ ] **Step 4: Implement explicit sync and offline check**

Sync writes through temp files only after validating manifest and hash; rejects short refs, redirects and schema/version mismatch. `contract:check` recomputes hash, runs `openapi-typescript`, compares generated bytes, and performs no network calls.

- [ ] **Step 5: Sync the exact SaaS contract and verify GREEN**

Run: `npm run contract:sync -- --source-dir <saas-worktree> --ref <saas-full-sha> && npm run contract:check && npm test -- --test-name-pattern="verified SaaS contract"`
Expected: generated files clean and test PASS.

- [ ] **Step 6: Commit**

```bash
git add package.json package-lock.json tsconfig.json .gitignore contracts scripts src/generated test/contract.test.ts
git commit -m "chore: initialize locked MCP contract"
```

## Task 2: Typed REST client with safe failures

**Files:**
- Create: `src/api/errors.ts`
- Create: `src/api/client.ts`
- Create: `src/config.ts`
- Create: `test/apiClient.test.ts`
- Create: `test/config.test.ts`

**Interfaces:**
- Produces `BelfApiError` with `status`, stable `code`, safe `message`, `requestId`, optional safe `details`, `retryAfterSeconds`.
- Produces `createBelfApiClient(options): BelfApiClient`; options are `{ baseUrl, token, fetchImpl?, timeoutMs?, requestIdFactory? }`.
- `BelfApiClient` methods: `me`, `listProjects`, `listProjectMembers`, `listTasks`, `createTask`, `updateTask`, `addTaskComment` using generated OpenAPI types.
- Produces `parseApiBaseUrl(value, mode): URL`, `readStdioConfig(env)` and `readHttpConfig(env)`.

- [ ] **Step 1: Write failing API client tests**

Assert exact method/path/query/body, bearer/request-id headers, write idempotency header, 10s timeout, `redirect:"error"`, pagination, 204/JSON handling, stable upstream error parsing, malformed non-JSON error, and redaction. Assert production rejects HTTP/userinfo/query/hash and local allows only loopback HTTP.

- [ ] **Step 2: Run tests and confirm RED**

Run: `npm test -- --test-name-pattern="BELF API client|MCP config"`
Expected: FAIL because client/config modules are absent.

- [ ] **Step 3: Implement validated config**

Production default is exactly `https://cloud.belf.uz/api/v1`; normalize one trailing slash only. Do not include token/base credentials in thrown configuration messages.

- [ ] **Step 4: Implement typed REST methods**

Use one private `request(operation, init)` that sets `AbortSignal.timeout`, rejects redirects, parses the error envelope defensively and returns the contract output type. Do not retry writes or reads in v1.

- [ ] **Step 5: Run tests and confirm GREEN**

Run: `npm test -- --test-name-pattern="BELF API client|MCP config" && npm run typecheck`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add src/api src/config.ts test/apiClient.test.ts test/config.test.ts
git commit -m "feat: add typed BELF API client"
```

## Task 3: MCP tool registry and shared server factory

**Files:**
- Create: `src/tools/definitions.ts`
- Create: `src/tools/handlers.ts`
- Create: `src/server.ts`
- Create: `test/tools.test.ts`
- Create: `test/server.test.ts`

**Interfaces:**
- Consumes: Task 2 `BelfApiClient` and `/me` scopes.
- Produces immutable `toolDefinitions` for `list_projects`, `list_project_members`, `list_tasks`, `create_task`, `update_task`, `add_task_comment`.
- Produces `createToolHandlers(api): Record<ToolName, ToolHandler>`.
- Produces async `createBelfMcpServer({ api, serverName?, serverVersion? }): Promise<McpServer>`; it calls `api.me()` once and registers only tools allowed by scopes.

- [ ] **Step 1: Write failing tool mapping tests**

For each tool assert Zod rejects unknown/missing/over-limit fields, its property/required set matches the locked OpenAPI operation, maps route params/query/body exactly, passes requestId only as idempotency key, returns JSON text plus identical structuredContent, and converts `BelfApiError` to `isError` without secret/stack.

- [ ] **Step 2: Run tests and confirm RED**

Run: `npm test -- --test-name-pattern="MCP tools|server factory"`
Expected: FAIL because registry/factory are absent.

- [ ] **Step 3: Implement definitions and handlers**

Copy descriptions/limits from locked OpenAPI, set `readOnlyHint`, `idempotentHint`, `openWorldHint:false`; write tools are idempotent and `update_task` has `destructiveHint:true`. No handler contains URL construction.

- [ ] **Step 4: Implement scope-aware server factory**

Register `list_projects`/members for `projects:read`, `list_tasks` for `tasks:read`, create/update for `tasks:write`, comment for `comments:write`. Invalid `/me` rejects factory creation before protocol connect.

- [ ] **Step 5: Run tests and confirm GREEN**

Run: `npm test -- --test-name-pattern="MCP tools|server factory" && npm run typecheck`
Expected: PASS; read-only token lists no write tools.

- [ ] **Step 6: Commit**

```bash
git add src/tools src/server.ts test/tools.test.ts test/server.test.ts
git commit -m "feat: expose BELF project tools"
```

## Task 4: stdio executable

**Files:**
- Create: `src/stdio.ts`
- Create: `test/stdio.test.ts`
- Modify: `package.json` only if the bin/build entry needs correction

**Interfaces:**
- Consumes: `readStdioConfig`, `createBelfApiClient`, `createBelfMcpServer`.
- Produces executable `belf-mcp` using official MCP v2 stdio transport.
- Exit codes: 0 for normal EOF/shutdown, 1 for safe config/auth/startup failure.

- [ ] **Step 1: Write failing child-process tests**

Spawn the built/tsx entry with a fake BELF API server. Assert initialize → listTools → callTool, read-only filtering, same write UUID header, stdout contains only protocol frames, diagnostic goes to stderr, missing/invalid token exits 1 without echo.

- [ ] **Step 2: Run tests and confirm RED**

Run: `npm test -- --test-name-pattern="stdio transport"`
Expected: FAIL because entrypoint is absent.

- [ ] **Step 3: Implement stdio startup and shutdown**

Perform config and `/me` validation before connect; use `console.error` only; handle SIGINT/SIGTERM and stdin EOF once; never print startup banners to stdout.

- [ ] **Step 4: Run tests and confirm GREEN**

Run: `npm test -- --test-name-pattern="stdio transport" && npm run build`
Expected: PASS and `dist/stdio.js` begins with executable shebang.

- [ ] **Step 5: Commit**

```bash
git add src/stdio.ts test/stdio.test.ts package.json package-lock.json
git commit -m "feat: serve BELF MCP over stdio"
```

## Task 5: Stateless Streamable HTTP service

**Files:**
- Create: `src/http.ts`
- Create: `test/http.test.ts`

**Interfaces:**
- Consumes: Task 2/3 factories and official `@modelcontextprotocol/node` Streamable HTTP adapter.
- Produces `createHttpServer(config, deps?): http.Server` with `GET /healthz`, MCP methods on `/mcp`, and 404 elsewhere.
- Produces `startHttpServer()` entrypoint using `PORT` default 8080.

- [ ] **Step 1: Write failing HTTP transport tests**

Use official MCP client transport against an ephemeral server. Assert health has no upstream call; missing/malformed token 401; invalid token mirrors safe status; initialize/list/call works; sessions are stateless; GET/DELETE behavior follows MCP v2; body >1 MiB is 413; bad Host/Origin rejected; request base URL cannot change upstream.

- [ ] **Step 2: Run tests and confirm RED**

Run: `npm test -- --test-name-pattern="Streamable HTTP"`
Expected: FAIL because HTTP entrypoint is absent.

- [ ] **Step 3: Implement HTTP security shell**

Validate Host against `MCP_PUBLIC_ORIGIN` and validate any present Origin against parsed `MCP_ALLOWED_ORIGINS` before reading body, apply 1 MiB limit and 30s server request timeout, require exact BELF bearer shape, add `Cache-Control:no-store`, and create one stateless server/transport per MCP request.

- [ ] **Step 4: Connect shared factory to Streamable HTTP**

Use JSON response mode and no legacy SSE route. Map upstream auth failure before SDK handling; close transport/server objects on response close without leaking listeners.

- [ ] **Step 5: Run tests and confirm GREEN**

Run: `npm test -- --test-name-pattern="Streamable HTTP" && npm run build`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add src/http.ts test/http.test.ts
git commit -m "feat: serve BELF MCP over HTTP"
```

## Task 6: Architecture guard, container and CI

**Files:**
- Create: `test/architecture.test.ts`
- Create: `Dockerfile`
- Create: `.dockerignore`
- Create: `.github/workflows/ci.yml`
- Create: `README.md`

**Interfaces:**
- Produces multi-stage non-root Node container running `node dist/http.js` with port 8080 and `/healthz` healthcheck.
- Produces CI order: `npm ci` → `contract:check` → `typecheck` → tests → build → `npm pack --dry-run` → container build.

- [ ] **Step 1: Write failing architecture tests**

Scan manifests/source for `@prisma`, `prisma`, `pg`, `postgres`, Supabase clients, `.sql`, `belf-saas` imports and token-like log statements. Assert both entries import the shared factory and tools import only `src/api`/generated types.

- [ ] **Step 2: Run test and confirm RED for missing packaging**

Run: `npm test -- --test-name-pattern="architecture boundary"`
Expected: FAIL until required entries/package metadata exist; it must never be weakened to ignore source files.

- [ ] **Step 3: Implement container and CI**

The image copies only production dependencies/dist/contracts, runs as numeric non-root user, exposes no build secret and has no default BELF token. CI uses exact lockfile.

- [ ] **Step 4: Write operator README**

Document remote URL shape, stdio JSON config, all env vars, security/redaction, local mock/staging commands, contract sync and explicit statement “no database access”. Do not include a real token.

- [ ] **Step 5: Run packaging checks and confirm GREEN**

Run: `npm run check && npm pack --dry-run && docker build -t belf-mcp:test .`
Expected: all PASS; package includes dist/contracts/README only as intended; image healthcheck succeeds when run with fake upstream config.

- [ ] **Step 6: Commit**

```bash
git add test/architecture.test.ts Dockerfile .dockerignore .github README.md package.json package-lock.json
git commit -m "chore: harden MCP service delivery"
```

## Task 7: Full protocol verification and release handoff

**Files:**
- Create: `test/endToEnd.test.ts`
- Create: `docs/release-v1.md`

**Interfaces:**
- Produces one fake SaaS contract server exercised by both MCP transports with the same six tool scenarios.
- Produces release note with locked SaaS ref/hash, package/container commands, rollout/rollback and docs inputs.

- [ ] **Step 1: Add dual-transport end-to-end test**

Run read-only and read/write tokens through stdio and HTTP; assert identical tool results/error structuredContent, pagination, version conflict, scope filtering, idempotency header reuse, upstream timeout and safe requestId propagation.

- [ ] **Step 2: Run complete verification**

Run: `npm run check && npm pack --dry-run && git diff --exit-code -- contracts src/generated`
Expected: all exit 0 and generated files clean.

- [ ] **Step 3: Inspect dependency and boundary evidence**

Run: `npm ls --all && rg -n "prisma|postgres|supabase|\.sql" package.json package-lock.json src scripts test`
Expected: `npm ls` clean; only intentional negative assertions/documentation matches, no runtime DB dependency.

- [ ] **Step 4: Commit**

```bash
git add test/endToEnd.test.ts docs/release-v1.md
git commit -m "test: verify MCP transports end to end"
```

- [ ] **Step 5: Capture documentation inputs**

Run: `git rev-parse HEAD && node -e "const l=require('./contracts/contract.lock.json'); console.log(l.ref,l.apiVersion,l.openapiSha256)"`
Expected: MCP full SHA plus the exact SaaS ref/version/hash for the documentation repo.


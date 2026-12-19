# BELF Integrations Documentation v1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Превратить `belf-documentation` в публичный, проверяемый MkDocs-сайт для REST API и MCP v1 с OpenAPI/Postman, зафиксированными на exact SaaS contract hash.

**Architecture:** Репозиторий хранит vendored OpenAPI/manifest/lock и генерирует API reference, downloadable OpenAPI и Postman collection детерминированно. Ручные русскоязычные guides объясняют token/scopes, MCP transports, retries и безопасность; CI проверяет hash, схемы, примеры, ссылки и strict MkDocs build. Сайт не импортирует код и не обращается к SaaS во время build/runtime.

**Tech Stack:** Python 3.12+, MkDocs 1.6.1, Material for MkDocs 9.7.7, PyYAML 6.0.3, openapi-spec-validator 0.7.2, stdlib `unittest`, Cloudflare Pages/Wrangler 4.166.0.

**Spec:** `docs/superpowers/specs/2026-12-19-belf-integrations-v1-design.md` в этом репозитории (design commit `ebc088ceb91e3c900d1b5df407397164d884e09c`).

## Global Constraints

- Рабочая ветка: `codex/integrations-v1`, основание — commit `main`, содержащий этот план (spec parent `ebc088ceb91e3c900d1b5df407397164d884e09c`), worktree `/home/aledon/.codex/worktrees/integrations-v1/belf-documentation`.
- SaaS prerequisite: exact full commit/hash из Task 8 SaaS-плана; MCP instructions используют проверенный interface/transport из MCP-плана.
- Canonical API определяется только vendored SaaS OpenAPI; hand-written docs не добавляют endpoints/fields/codes.
- Contract lock содержит full 40-char source ref, `apiMajor:1`, `apiVersion:1.0.0` и exact SHA-256.
- Build и tests работают offline; network используется только explicit `contract:sync` и deploy.
- Основной язык v1 — русский; API/tool/scope/error identifiers не переводятся.
- Public URLs: site `https://docs.belf.uz/`, SaaS API `https://cloud.belf.uz/api/v1`, remote MCP `https://mcp.belf.uz/mcp`.
- Все примеры используют `$BELF_TOKEN`, UUID placeholders и synthetic IDs; реальный token/organization/user data запрещены.
- Write examples всегда показывают `Idempotency-Key`; retry сохраняет тот же UUID.
- OpenAPI/Postman/reference output детерминирован и коммитится; CI падает при generation diff.
- Docs объясняют, что BELF core/browser не требует desktop client; установленный client может требоваться только `employee-monitoring`.
- Deployment workflow остаётся manual/draft-safe до настройки Cloudflare Pages project; никакой автоматической публикации из feature branch.

## Review Focus

- Secret-like string или Authorization value попал в Markdown/Postman: secret scanner останавливает build (Task 4).
- Generated reference расходится с enum/required/status/error из OpenAPI: golden generation check падает (Task 2).
- Write retry example создаёт новый UUID: example test обнаруживает разные keys (Tasks 2–4).
- Read-only profile описан как способный писать или VIEWER как writer: authorization matrix test/wording fixture падает (Task 3).
- Source ref/hash одного consumer отличается от SaaS/MCP: release lock check блокирует deploy (Task 5).

---

## File Map

- `contracts/integrations-v1.openapi.json`, `contracts/integrations-v1.manifest.json`, `contracts/contract.lock.json` — pinned source contract.
- `scripts/sync_contract.py` — explicit local/GitHub sync with atomic validation.
- `scripts/generate_reference.py` — OpenAPI → Markdown endpoint pages/download copy.
- `scripts/generate_postman.py` — OpenAPI → deterministic Postman 2.1 collection.
- `scripts/check_docs.py` — hashes, generated diff, links, placeholders and secret/example checks.
- `mkdocs.yml`, `requirements.txt` — site/build definition.
- `docs/` — public content/assets/downloads/generated API pages.
- `tests/` — contract, generator, examples and navigation tests.
- `.github/workflows/ci.yml`, `.github/workflows/deploy.yml` — validation and manual Cloudflare Pages deploy.

## Task 1: MkDocs scaffold and verified contract lock

**Files:**
- Modify: `README.md` (create if absent)
- Create: `requirements.txt`
- Create: `mkdocs.yml`
- Create: `.gitignore`
- Create: `contracts/integrations-v1.openapi.json`
- Create: `contracts/integrations-v1.manifest.json`
- Create: `contracts/contract.lock.json`
- Create: `scripts/sync_contract.py`
- Create: `tests/test_contract.py`
- Create: `docs/index.md`
- Create: `docs/assets/belf.css`
- Create: `docs/assets/mark.svg`

**Interfaces:**
- Produces `python scripts/sync_contract.py --source-dir <saas-checkout> --ref <full-sha>` and GitHub `--repo/--ref` mode.
- Produces Python `load_locked_contract(root) -> tuple[dict, dict, dict]` shared by generators/checker.
- Produces site metadata `site_url: https://docs.belf.uz/`, RU search/theme and strict nav root.

- [ ] **Step 1: Write failing contract tests**

Assert full source ref, API version/major, manifest/lock equality, recomputed canonical OpenAPI SHA, expected seven operations, no internal token-management paths and no member email field.

```py
def test_contract_is_exactly_pinned(self):
    api, manifest, lock = load_locked_contract(ROOT)
    self.assertRegex(lock["ref"], r"^[0-9a-f]{40}$")
    self.assertEqual(openapi_sha(api), lock["openapiSha256"])
    self.assertEqual(lock["openapiSha256"], manifest["openapiSha256"])
```

- [ ] **Step 2: Run test and confirm RED**

Run: `python -m unittest tests.test_contract -v`
Expected: FAIL because sync/helper/artifacts do not exist.

- [ ] **Step 3: Implement atomic contract sync**

Validate OpenAPI 3.1 shape, manifest, full ref and hash in a temp directory before replacing all three target files. Local source mode is required for cross-repo development; GitHub mode rejects redirects to a different host and never accepts `main` as lock ref.

- [ ] **Step 4: Sync exact SaaS artifacts and scaffold MkDocs**

Pin requirements exactly: `mkdocs==1.6.1`, `mkdocs-material==9.7.7`, `openapi-spec-validator==0.7.2`, `PyYAML==6.0.3`. Port/rework only visual assets from old PR SHA `5a827ad`; do not copy its generated API.

- [ ] **Step 5: Install the pinned documentation toolchain**

Run: `python -m pip install -r requirements.txt`
Expected: all four exact direct versions install successfully; `pip check` exits 0.

- [ ] **Step 6: Verify GREEN and build skeleton**

Run: `python -m unittest tests.test_contract -v && mkdocs build --strict`
Expected: PASS and `site/index.html` exists.

- [ ] **Step 7: Commit**

```bash
git add README.md requirements.txt mkdocs.yml .gitignore contracts scripts/sync_contract.py tests/test_contract.py docs/index.md docs/assets
git commit -m "chore: initialize locked API documentation"
```

## Task 2: Deterministic API reference and Postman collection

**Files:**
- Create: `scripts/generate_reference.py`
- Create: `scripts/generate_postman.py`
- Create: `tests/test_generators.py`
- Create: `docs/api/*.md` (generated seven pages)
- Create: `docs/downloads/integrations-v1.openapi.json` (generated copy)
- Create: `docs/downloads/belf-integrations-v1.postman_collection.json` (generated)
- Modify: `mkdocs.yml`

**Interfaces:**
- Produces `python scripts/generate_reference.py [--check]` and `python scripts/generate_postman.py [--check]`.
- `render_operation(method, path, operation, components) -> str` fully resolves local `$ref` and emits endpoint docs.
- `build_postman(openapi) -> dict` emits Postman schema v2.1 with variables `baseUrl`, `token`, `projectId`, `taskId`, `assigneeId`, `taskVersion` and per-write UUID variable.

- [ ] **Step 1: Write failing generator tests**

Assert one page per operationId, exact method/path/status/required fields, error link, read pagination, write `Idempotency-Key`, RFC3339/null examples, Postman bearer variable, prerequest script reusing one UUID, response tests and byte-identical second generation.

- [ ] **Step 2: Run tests and confirm RED**

Run: `python -m unittest tests.test_generators -v`
Expected: FAIL because generators are absent.

- [ ] **Step 3: Implement reference generator**

Generate Russian prose only around contract metadata; never invent fields. The download OpenAPI is a byte-for-byte copy of locked artifact. Use atomic writes and sorted JSON.

- [ ] **Step 4: Implement Postman generator**

Use collection-level bearer `{{token}}`; write requests include `Idempotency-Key: {{<operation>IdempotencyKey}}`. Prerequest fills the variable only when empty; response script updates taskId/version only after successful create/update.

- [ ] **Step 5: Generate and verify GREEN**

Run: `python scripts/generate_reference.py && python scripts/generate_postman.py && python -m unittest tests.test_generators -v && python scripts/generate_reference.py --check && python scripts/generate_postman.py --check`
Expected: all PASS and no diff on second generation.

- [ ] **Step 6: Commit**

```bash
git add scripts/generate_reference.py scripts/generate_postman.py tests/test_generators.py docs/api docs/downloads mkdocs.yml
git commit -m "feat: generate API and Postman reference"
```

## Task 3: User and developer guides

**Files:**
- Create: `docs/getting-started/index.md`
- Create: `docs/getting-started/tokens-and-scopes.md`
- Create: `docs/getting-started/rest-api.md`
- Create: `docs/mcp/remote.md`
- Create: `docs/mcp/stdio.md`
- Create: `docs/guides/pagination.md`
- Create: `docs/guides/idempotency-and-retries.md`
- Create: `docs/reference/errors.md`
- Create: `docs/security.md`
- Create: `docs/changelog.md`
- Create: `tests/test_content.py`
- Modify: `docs/index.md`
- Modify: `mkdocs.yml`

**Interfaces:**
- Consumes: locked API identifiers and final MCP executable/env/URL from `belf-mcp` plan.
- Produces complete RU navigation and copy-paste-safe curl, remote MCP and stdio configuration examples.
- Documents matrices: profiles→scopes, operations→scopes, project roles→read/write.

- [ ] **Step 1: Write failing content tests**

Assert every scope/tool/error code appears in exactly the appropriate guide/reference, all write curl examples have UUID idempotency headers, remote/stdio examples use correct URL/env, VIEWER is read-only, tokens are self-owned and browser flow states no desktop requirement.

- [ ] **Step 2: Run tests and confirm RED**

Run: `python -m unittest tests.test_content -v`
Expected: FAIL because guide files are absent.

- [ ] **Step 3: Write getting-started and REST guides**

Flow: create own token in `/account/integrations`, copy once, call `/me`, list projects/tasks, perform one write, revoke. Explain 30-day expiry, profiles, project-role intersection and module-disabled behavior.

- [ ] **Step 4: Write both MCP setup guides**

Remote example targets `https://mcp.belf.uz/mcp` and bearer secret storage supported by the host. Stdio example invokes installed `belf-mcp` with `BELF_API_TOKEN` in host env, never CLI args. Explain six tools and scope-based visibility.

- [ ] **Step 5: Write behavior/security/reference guides**

Cover opaque cursor, optimistic version, exact idempotency state/retry rules, stable envelope/catalog/details, rate limit, redaction, self-owned tokens, HTTPS and monitoring-client separation. Changelog starts with `1.0.0` and pinned contract hash.

- [ ] **Step 6: Run content/build checks and confirm GREEN**

Run: `python -m unittest tests.test_content -v && mkdocs build --strict`
Expected: PASS with every page present in nav.

- [ ] **Step 7: Commit**

```bash
git add docs mkdocs.yml tests/test_content.py
git commit -m "docs: explain BELF integrations v1"
```

## Task 4: Offline quality, link and secret checks

**Files:**
- Create: `scripts/check_docs.py`
- Create: `tests/test_quality.py`
- Modify: `README.md`

**Interfaces:**
- Produces one command `python scripts/check_docs.py` running contract validation, generated checks, Markdown/nav/local-link validation, code-example invariants and secret scan.
- Secret scan allows literal placeholders `$BELF_TOKEN`, `{{token}}`, `belf_int_v1_REDACTED` only; rejects `belf_int_v1_` followed by 43 base64url chars.

- [ ] **Step 1: Write failing checker tests with bad fixtures**

Fixtures cover broken local anchor/file, nav omission, generated drift, a real-shape token, bare production Authorization header, write example without idempotency and a retry with changed UUID.

- [ ] **Step 2: Run tests and confirm RED**

Run: `python -m unittest tests.test_quality -v`
Expected: FAIL because checker is absent.

- [ ] **Step 3: Implement offline checker**

Return non-zero with file/line/actionable message. Ignore only `site/`, `.git/`, virtualenv and binary assets; never skip `docs/downloads` or Postman JSON.

- [ ] **Step 4: Document local contributor workflow**

README order: create venv/install pinned requirements → explicit contract sync → generate → `check_docs.py` → `mkdocs serve/build`. State that contract change commits regenerated outputs together.

- [ ] **Step 5: Run full offline check and confirm GREEN**

Run: `python -m unittest discover -s tests -v && python scripts/check_docs.py && mkdocs build --strict`
Expected: all PASS.

- [ ] **Step 6: Commit**

```bash
git add scripts/check_docs.py tests/test_quality.py README.md
git commit -m "test: verify documentation integrity"
```

## Task 5: CI, manual deploy and cross-repo release lock

**Files:**
- Create: `.github/workflows/ci.yml`
- Create: `.github/workflows/deploy.yml`
- Create: `docs/release-notes/integrations-v1.md`
- Modify: `mkdocs.yml`
- Modify: `contracts/contract.lock.json` only if final SaaS ref changed
- Regenerate: `docs/api/*`, `docs/downloads/*`

**Interfaces:**
- CI: Python setup/cache, pinned install, unittest, `check_docs.py`, strict build, upload `site/` artifact.
- Manual deploy: `workflow_dispatch`, depends on CI-equivalent checks, Node 22, `npx wrangler@4.166.0 pages deploy site --project-name=belf-documentation --branch=main`.
- Release note records SaaS full ref/hash and MCP full ref; deploy refuses non-main or dirty generated artifacts.

- [ ] **Step 1: Add CI workflow and validate commands locally**

Run: `python -m unittest discover -s tests -v && python scripts/check_docs.py && mkdocs build --strict`
Expected: PASS using the same commands as CI.

- [ ] **Step 2: Add guarded manual deploy workflow**

Use GitHub `production` environment and required Cloudflare secrets; do not run on push. Build before deploy and pass only the rendered `site/` directory.

- [ ] **Step 3: Pin final cross-repo release evidence**

Compare documentation lock with final SaaS `contracts/integrations-v1.manifest.json` and MCP `contracts/contract.lock.json`; exact SaaS ref/version/hash must match. Record MCP commit separately in release note.

- [ ] **Step 4: Run final verification**

Run: `python -m unittest discover -s tests -v && python scripts/check_docs.py && mkdocs build --strict && git diff --exit-code -- contracts docs/api docs/downloads`
Expected: all exit 0 and generated/locked files clean.

- [ ] **Step 5: Commit**

```bash
git add .github mkdocs.yml contracts docs scripts tests README.md
git commit -m "chore: prepare integrations docs release"
```

- [ ] **Step 6: Capture release output**

Run: `git rev-parse HEAD && python -c "import json; x=json.load(open('contracts/contract.lock.json')); print(x['ref'],x['apiVersion'],x['openapiSha256'])"`
Expected: documentation SHA plus exact SaaS ref, `1.0.0`, 64 lowercase hex hash.


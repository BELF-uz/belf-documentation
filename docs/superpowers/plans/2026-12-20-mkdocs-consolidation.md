# BELF MkDocs Consolidation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Centralize current BELF public documentation in MkDocs and remove the Docusaurus publication from `Belf.uz`.

**Architecture:** `belf-documentation` owns all public product, desktop, deployment, REST, and MCP documentation. `Belf.uz` remains the marketing and download site and links to the canonical external documentation origin without shipping a second documentation runtime.

**Tech Stack:** MkDocs Material, Python `unittest`, React/TypeScript, Node.js, Vitest, repository boundary scripts.

**Spec:** `docs/superpowers/specs/2026-12-20-mkdocs-consolidation-design.md`

## Global Constraints

- Preserve the locked Integrations v1 OpenAPI, generated REST reference, Postman collection, and MCP transport facts.
- BELF core works in a browser without a desktop client; only optional modules such as `employee-monitoring` may require it.
- Endpoint users need no Rust, Cargo, Node.js, or .NET SDK.
- Do not publish unverified cloud-provider or region promises.
- Keep the official download and support values exact: `https://belf.uz/download/`, `DRM-Digital-Revolution-Makers/BELF-releases`, and `info@drm.it.com`.
- Keep internal `Belf.uz/docs/` engineering files that are unrelated to the Docusaurus public site.
- Do not deploy to or test in production.

## Review Focus

- A stale API/MCP fact from `belf-saas` PR #2 must not override the locked current contract; existing contract tests own this case.
- A local `/docs/` link in production UI must fail the new documentation-boundary test.
- A transitive Docusaurus package left in the lockfile must fail the boundary test.
- A new public Markdown page omitted from MkDocs navigation must fail the existing navigation checker.
- Unsupported fixed cloud-provider claims must fail the product-documentation test.

---

### Task 1: Add current product and desktop documentation to MkDocs

**Files:**
- Create: `tests/test_product_docs.py`
- Create: `docs/product/overview.md`
- Create: `docs/desktop/download-and-install.md`
- Create: `docs/desktop/update-and-support.md`
- Create: `docs/deployment/options.md`
- Modify: `mkdocs.yml`
- Modify: `docs/index.md`
- Modify: `README.md`

**Interfaces:**
- Consumes: current repository facts and the locked Integrations v1 documentation.
- Produces: four canonical product guides reachable through MkDocs navigation.

- [x] **Step 1: Write the failing content and navigation tests**

Assert the four paths exist in `mkdocs.yml`, the exact download/release/support values are present, browser/client boundaries are explicit, endpoint toolchains are not required, Windows versus limited adapters are honest, and fixed UzCloud/AWS promises are absent.

- [x] **Step 2: Run the focused test and verify RED**

Run: `.venv/bin/python -m unittest tests.test_product_docs -v`

Expected: FAIL because the four pages and navigation entries do not exist.

- [x] **Step 3: Add the four pages and navigation**

Write current, task-oriented guidance; update the landing page and repository README to define the broader MkDocs ownership boundary.

- [x] **Step 4: Run focused and complete MkDocs checks**

Run: `.venv/bin/python -m unittest tests.test_product_docs -v`

Run: `.venv/bin/python -m unittest discover -s tests -v`

Run: `.venv/bin/python scripts/check_docs.py`

Run: `.venv/bin/mkdocs build --strict`

Expected: all commands PASS.

- [x] **Step 5: Commit**

Commit the test, pages, navigation, spec, and plan as one independently valid documentation change.

### Task 2: Remove Docusaurus from `Belf.uz`

**Files:**
- Create: `scripts/test-documentation-boundary.mjs`
- Modify: `package.json`
- Modify: `package-lock.json`
- Modify: `README.md`
- Modify: `.gitignore`
- Modify: `scripts/build.mjs`
- Modify: `scripts/check-links.mjs`
- Modify: `public/robots.txt`
- Modify: `public/sitemap.xml`
- Modify: `src/shared/i18n/navigation.json`
- Modify: affected navigation/download/footer tests and components
- Delete: `documentation/**`, `sidebars.ts`, `src/css/docs.css`, and the eight public Docusaurus Markdown pages listed in the spec

**Interfaces:**
- Consumes: canonical docs origin `https://docs.belf.uz/` from Task 1.
- Produces: a marketing build with no Docusaurus runtime or local docs publication.

- [ ] **Step 1: Add the failing documentation-boundary test**

The Node script must reject Docusaurus files/scripts/dependencies/lock entries, local production `/docs/` links, and local docs sitemap/robots entries. Add it to the normal architecture quality command.

- [ ] **Step 2: Run the test and verify RED**

Run: `npm run test:documentation-boundary`

Expected: FAIL and report the current Docusaurus boundary violations.

- [ ] **Step 3: Remove Docusaurus and point UI to external MkDocs**

Delete only public Docusaurus assets/content; keep internal engineering docs. Remove scripts/dependencies, regenerate `package-lock.json`, update build/link/SEO outputs, and change production UI links and their tests to `https://docs.belf.uz/`.

- [ ] **Step 4: Run focused and complete site checks**

Run: `npm run test:documentation-boundary`

Run: `npm run check`

Run: `npm run test:architecture`

Run: `npm run check:cycles`

Run: `npm run check:links`

Run: `npm run test:seo`

Expected: all commands PASS, with no `dist/docs` output.

- [ ] **Step 5: Commit**

Commit boundary test, removals, link updates, and regenerated lockfile together.

### Task 3: Cross-repository audit and handoff

**Files:**
- Modify only files required by a discovered test-backed omission.

**Interfaces:**
- Consumes: Task 1 and Task 2 commits.
- Produces: verified branches and draft pull requests with explicit evidence.

- [ ] **Step 1: Audit diffs and stale references**

Search both repositories for Docusaurus, production `/docs/`, unsupported fixed provider claims, stale MCP endpoints, and stale token paths. Confirm remaining `/docs/` strings are internal/historical or external vendor URLs.

- [ ] **Step 2: Run fresh verification**

Repeat the complete commands from both tasks and inspect clean `git diff --check` results.

- [ ] **Step 3: Update draft pull requests**

Push MkDocs changes to the existing documentation draft PR, create a separate draft PR for `Belf.uz`, and attach both to the work session. Do not deploy.

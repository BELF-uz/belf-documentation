# BELF Public Documentation Consolidation Design

## Purpose

Make `belf-documentation` the single public documentation site on MkDocs and
remove the second Docusaurus publication from `Belf.uz`. The marketing site
must link to `https://docs.belf.uz/`; it must not build or publish a local
`/docs/` tree.

## Sources and precedence

The source material is the closed `belf-saas` PR #2, the existing Docusaurus
pages in `Belf.uz`, and the current contracts and architecture documented in
`belf-documentation`, `belf-mcp`, `belf-client`, and
`belf-employee-monitoring`. Current executable contracts and repository state
win over older prose.

The old PR is not copied verbatim. Its six-operation API count, old token URL,
and old MCP endpoint are superseded by the locked Integrations v1 contract:
seven public REST operations, `/account/integrations`, and
`https://mcp.belf.uz/mcp`.

## Public information to preserve

- BELF core works in a browser and does not require a desktop client.
- The optional `employee-monitoring` module can require the installed client.
- End users do not install Rust, Cargo, Node.js, or a .NET SDK.
- The official download entry point is `https://belf.uz/download/`; release
  artifacts are published through
  `DRM-Digital-Revolution-Makers/BELF-releases` and must be verified before
  installation.
- Full monitoring parity is currently a Windows capability. Linux and macOS
  adapters remain limited until their capabilities are explicitly completed.
- BELF supports managed cloud and self-hosted deployment. A cloud vendor or
  region is deployment-specific and must not be promised as a universal fact.
- Installation must respect employee notice, consent, organizational policy,
  and applicable law. Support contact: `info@drm.it.com`.

## MkDocs information architecture

Keep the locked REST/MCP documentation intact and add four user-facing pages:

- `product/overview.md`: browser core, optional modules, client boundary;
- `desktop/download-and-install.md`: supported packages, verification,
  installation, license/module activation;
- `desktop/update-and-support.md`: safe updates and troubleshooting;
- `deployment/options.md`: managed cloud versus self-hosted without unsupported
  provider claims.

All pages belong to the explicit MkDocs navigation and are checked offline.

## Marketing-site boundary

Delete only the Docusaurus application and its public content: its config,
sidebar, theme CSS, public Docusaurus Markdown, scripts, and dependencies.
Retain internal engineering documents under `docs/`. Replace product links to
the former `/docs/` route with the canonical external documentation URL.
Remove the local docs sitemap and robots entries.

## Verification

Add tests that fail if required product facts disappear, stale provider claims
return, the marketing site regains Docusaurus dependencies/configuration, or a
production UI link points at local `/docs/`. Run MkDocs unit/offline/strict
build checks and the complete non-browser `Belf.uz` quality suite.

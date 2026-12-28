from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

import yaml

from scripts.sync_contract import load_locked_contract


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
GUIDES = (
    "getting-started/postman.md",
    "developers/modules/overview.md",
    "developers/modules/compatibility.md",
    "developers/modules/cli.md",
    "developers/modules/manifest.md",
    "developers/modules/profiles.md",
    "developers/modules/contracts.md",
    "developers/modules/packaging.md",
    "developers/modules/publishing.md",
    "admin/modules/buy-enable-install.md",
    "admin/modules/offline-revocation.md",
    "admin/modules/troubleshooting.md",
    "desktop/employee-monitoring.md",
    "security/commercial-modules.md",
    "getting-started/index.md",
    "getting-started/tokens-and-scopes.md",
    "getting-started/rest-api.md",
    "mcp/remote.md",
    "mcp/stdio.md",
    "guides/pagination.md",
    "guides/idempotency-and-retries.md",
    "reference/errors.md",
    "security.md",
    "changelog.md",
)
TOOLS = {
    "list_projects",
    "list_project_members",
    "list_tasks",
    "create_task",
    "update_task",
    "add_task_comment",
}


def text(relative: str) -> str:
    return (DOCS / relative).read_text("utf-8")


def nav_paths(value: object) -> set[str]:
    if isinstance(value, str):
        return {value}
    if isinstance(value, list):
        return set().union(*(nav_paths(item) for item in value)) if value else set()
    if isinstance(value, dict):
        return set().union(*(nav_paths(item) for item in value.values())) if value else set()
    return set()


class ContentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.api, _, cls.lock = load_locked_contract(ROOT)

    def test_all_guides_are_in_navigation(self) -> None:
        configured = nav_paths(yaml.safe_load((ROOT / "mkdocs.yml").read_text("utf-8"))["nav"])
        for guide in GUIDES:
            self.assertTrue((DOCS / guide).is_file(), guide)
            self.assertIn(guide, configured)
        for operation_id in (
            operation["operationId"]
            for path_item in self.api["paths"].values()
            for operation in path_item.values()
            if isinstance(operation, dict) and "operationId" in operation
        ):
            self.assertIn(f"api/{operation_id}.md", configured)

    def test_calendar_walkthrough_pins_source_and_orders_checks(self) -> None:
        guide = text("developers/modules/cli.md")
        commands = re.findall(r"```bash\n(.*?)\n```", guide, re.DOTALL)[0].splitlines()
        revision = "98c265704abe8b3056e3d43e5082c88831efd7311c02fad339cd919c191a4765"
        ordered = [
            "git clone https://github.com/BELF-uz/belf-sdk.git",
            "cd belf-sdk",
            f"git checkout --detach {revision}",
            "cargo build --locked -p belf-cli",
            'export PATH="$PWD/target/debug:$PATH"',
            "cd ..",
            "belf doctor",
            "belf module new calendar --preset fullstack",
            "cd calendar",
            "belf module generate",
            "belf module validate",
            "belf module check",
            "belf module test",
            "belf module package --output dist",
        ]
        indexes = [commands.index(command) for command in ordered]
        self.assertEqual(indexes, sorted(indexes))
        self.assertNotRegex(guide, r"(?m)^belf module (?:publish|build|dev)\b")
        manifest = text("developers/modules/manifest.md")
        for page, target in [(guide, "docs/cli.md"), (manifest, "schemas/belf.module-v1.schema.json")]:
            self.assertIn(f"https://github.com/BELF-uz/belf-sdk/blob/{revision}/{target}", page)
        self.assertIn("неизменяем", manifest)
        self.assertIn("тариф", manifest)

    def test_scope_and_role_matrices_are_complete_and_safe(self) -> None:
        guide = text("getting-started/tokens-and-scopes.md")
        scopes = set(self.api["components"]["schemas"]["IntegrationContext"]["properties"]["scopes"]["items"]["enum"])
        for scope in scopes:
            self.assertIn(f"`{scope}`", guide)
        for operation_id in TOOLS | {"get_integration_context"}:
            self.assertIn(f"`{operation_id}`", guide)
        self.assertRegex(guide, r"\| `VIEWER` \|[^\n]*(?:только чтение|читать)[^\n]*\|")
        self.assertNotRegex(guide, r"(?i)VIEWER[^\n]*(?:запис|write|измен|созда)")
        self.assertIn("`read_only`", guide)
        self.assertIn("`read_write`", guide)

    def test_mcp_guides_use_final_transport_contract(self) -> None:
        remote = text("mcp/remote.md")
        stdio = text("mcp/stdio.md")
        self.assertIn("https://mcp.belf.uz/mcp", remote)
        self.assertIn("Authorization", remote)
        self.assertNotIn("BELF_API_TOKEN", remote)
        self.assertIn("belf-mcp", stdio)
        self.assertIn("BELF_API_TOKEN", stdio)
        self.assertNotRegex(stdio, r"belf-mcp\s+--(?:token|api-token)")
        for tool in TOOLS:
            self.assertIn(f"`{tool}`", remote)
            self.assertIn(f"`{tool}`", stdio)

    def test_error_reference_is_exactly_contract_catalog(self) -> None:
        reference = text("reference/errors.md")
        codes = self.api["components"]["schemas"]["IntegrationError"]["properties"]["code"]["enum"]
        for code in codes:
            self.assertEqual(reference.count(f"`{code}`"), 1, code)
        self.assertIn('"requestId"', reference)
        self.assertIn('"details"', reference)

    def test_write_curl_examples_are_idempotent_and_retry_safe(self) -> None:
        content = "\n".join(text(path) for path in ("getting-started/index.md", "getting-started/rest-api.md", "guides/idempotency-and-retries.md"))
        blocks = re.findall(r"```bash\n(.*?)\n```", content, flags=re.DOTALL)
        writes = [block for block in blocks if "curl" in block and re.search(r"(?:-X|--request)\s+(?:POST|PATCH)", block)]
        self.assertGreaterEqual(len(writes), 4)
        for block in writes:
            self.assertIn("Idempotency-Key: $BELF_REQUEST_ID", block)
        retry = text("guides/idempotency-and-retries.md")
        self.assertEqual(retry.count("BELF_REQUEST_ID=\"10000000-0000-4000-8000-000000000001\""), 1)
        self.assertGreaterEqual(retry.count("Idempotency-Key: $BELF_REQUEST_ID"), 2)

    def test_browser_flow_uses_self_owned_tokens_without_desktop(self) -> None:
        start = text("getting-started/index.md")
        security = text("security.md")
        combined = f"{start}\n{security}".lower()
        self.assertIn("/account/integrations", start)
        self.assertIn("/me", start)
        self.assertIn("30 дней", start)
        self.assertRegex(combined, r"(?:собственн|свой)\w* токен")
        self.assertIn("не требует desktop client", combined)
        self.assertIn("employee-monitoring", combined)
        self.assertIn("отз", combined)

    def test_changelog_pins_the_release_contract(self) -> None:
        changelog = text("changelog.md")
        self.assertIn("1.0.0", changelog)
        self.assertIn(self.lock["ref"], changelog)
        self.assertIn(self.lock["openapiSha256"], changelog)


if __name__ == "__main__":
    unittest.main()

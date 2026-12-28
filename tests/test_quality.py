from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

import yaml

from scripts.check_docs import (
    check_examples,
    check_generated,
    check_links,
    check_navigation,
    check_release_lock,
    check_secrets,
    run_checks,
)
from scripts.generate_postman import generate_postman
from scripts.generate_reference import generate_reference


ROOT = Path(__file__).resolve().parents[1]


class QualityCheckerTests(unittest.TestCase):
    def test_reports_broken_file_anchor_and_navigation_omission(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            docs = root / "docs"
            docs.mkdir()
            (root / "mkdocs.yml").write_text("nav:\n  - Home: index.md\n", "utf-8")
            (docs / "index.md").write_text(
                "# Home\n\n[missing](missing.md)\n[present, wrong anchor](page.md#missing-heading)\n",
                "utf-8",
            )
            (docs / "page.md").write_text("# Present heading\n", "utf-8")
            (docs / "orphan.md").write_text("# Orphan\n", "utf-8")

            findings = [*check_links(root), *check_navigation(root)]
            messages = "\n".join(str(item) for item in findings)
            self.assertIn("missing.md", messages)
            self.assertIn("missing-heading", messages)
            self.assertIn("orphan.md", messages)

    def test_previous_public_routes_resolve_to_current_pages(self) -> None:
        rules = [line.split() for line in (ROOT / "docs/_redirects").read_text().splitlines() if line.strip()]
        redirects = {source: (target, status) for source, target, status in rules}
        self.assertEqual(len(redirects), len(rules), "duplicate redirect source")
        for old, new in {
            "access": "getting-started/tokens-and-scopes",
            "codex": "mcp/remote",
            "errors": "reference/errors",
            "postman": "getting-started/postman",
            "architecture": "developers/modules/overview",
            "cloud-saas": "deployment/options",
            "installation/download": "desktop/download-and-install",
            "installation/install": "desktop/download-and-install",
            "installation/update": "desktop/update-and-support",
            "help/license": "admin/modules/buy-enable-install",
            "help/troubleshooting": "desktop/update-and-support",
            "help/support": "desktop/update-and-support",
        }.items():
            for source in (f"/{old}", f"/{old}/"):
                self.assertEqual(redirects[source], (f"/{new}/", "301"))
            self.assertTrue((ROOT / "docs" / f"{new}.md").is_file())

    def test_reports_generated_drift(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            shutil.copytree(ROOT / "contracts", root / "contracts")
            generate_reference(root)
            generate_postman(root)
            page = root / "docs/api/list_projects.md"
            page.write_text(page.read_text("utf-8") + "\ndrift\n", "utf-8")

            messages = "\n".join(str(item) for item in check_generated(root))
            self.assertIn("generated API/reference is stale", messages)

    def test_reports_real_shape_secret_and_bare_authorization(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            docs = root / "docs"
            docs.mkdir()
            token = "belf_int_v1_" + "A" * 43
            unsafe_authorization = "Authorization: " + "Bearer copied-production-value"
            (docs / "index.md").write_text(
                f"# Bad\n\n`{token}`\n\n{unsafe_authorization}\n",
                "utf-8",
            )

            messages = "\n".join(str(item) for item in check_secrets(root))
            self.assertIn("integration token", messages)
            self.assertIn("unsafe Authorization", messages)

    def test_secret_scan_covers_non_documentation_text_files(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            workflow = root / ".github/workflows/deploy.yml"
            workflow.parent.mkdir(parents=True)
            workflow.write_text("token: " + "belf_int_v1_" + "B" * 43 + "\n", "utf-8")

            messages = "\n".join(str(item) for item in check_secrets(root))
            self.assertIn(".github/workflows/deploy.yml", messages)

    def test_reports_write_example_without_idempotency(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            docs = root / "docs"
            docs.mkdir()
            (docs / "index.md").write_text(
                "# Bad write\n\n```bash\ncurl -X POST https://cloud.belf.uz/api/v1/projects/project_demo/tasks\n```\n",
                "utf-8",
            )

            messages = "\n".join(str(item) for item in check_examples(root))
            self.assertIn("Idempotency-Key", messages)

    def test_reports_retry_that_changes_uuid(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            docs = root / "docs"
            docs.mkdir()
            (docs / "index.md").write_text(
                """# Неверный повтор

```bash
BELF_REQUEST_ID="10000000-0000-4000-8000-000000000001"
curl -X POST -H "Idempotency-Key: $BELF_REQUEST_ID" https://cloud.belf.uz/api/v1/projects/project_demo/tasks
BELF_REQUEST_ID="10000000-0000-4000-8000-000000000002"
curl -X POST -H "Idempotency-Key: $BELF_REQUEST_ID" https://cloud.belf.uz/api/v1/projects/project_demo/tasks
```
""",
                "utf-8",
            )

            messages = "\n".join(str(item) for item in check_examples(root))
            self.assertIn("retry changes UUID", messages)

    def test_reviewed_sources_are_exact_and_separate_from_releases(self) -> None:
        page = (ROOT / "docs/developers/modules/compatibility.md").read_text("utf-8")
        sources = {
            "belf-sdk": "98c265704abe8b3056e3d43e5082c88831efd7311c02fad339cd919c191a4765",
            "belf-saas": "ee1c92fee5eac69f5badd0228c32f36d97c02ab0",
            "belf-client": "c5b74e707e3501f6a304b26d3ece5315d3a74f57",
            "belf-employee-monitoring": "5c58b346dedbfc09b7bd111ff609c1e85a079742c6c2a7d68f66b477a3380bde",
        }
        for repo, revision in sources.items():
            self.assertIn(f"https://github.com/BELF-uz/{repo}/commit/{revision}", page)
        self.assertIn("https://github.com/BELF-uz/BELF-releases/releases/tag/v2.0.2", page)
        self.assertNotIn("/commit/main", page)

    def test_repository_passes_the_combined_offline_checker(self) -> None:
        self.assertEqual(run_checks(ROOT), [])

    def test_preview_artifact_quota_cannot_fail_documentation_validation(self) -> None:
        workflow = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text("utf-8"))
        steps = workflow["jobs"]["verify"]["steps"]
        upload = next(step for step in steps if step.get("name") == "Upload rendered site")

        self.assertIs(upload.get("continue-on-error"), True)

    def test_release_workflows_and_cross_repo_evidence_are_guarded(self) -> None:
        ci = (ROOT / ".github/workflows/ci.yml").read_text("utf-8")
        deploy = (ROOT / ".github/workflows/deploy.yml").read_text("utf-8")
        release = (ROOT / "docs/release-notes/integrations-v1.md").read_text("utf-8")

        order = [
            "pip install -r requirements.txt",
            "python -m unittest discover -s tests -v",
            "python scripts/check_docs.py",
            "mkdocs build --strict",
            "git diff --exit-code -- contracts docs/api docs/downloads",
        ]
        positions = [ci.index(command) for command in order]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("actions/upload-artifact@v4", ci)
        self.assertIn("path: site", ci)

        self.assertIn("workflow_dispatch:", deploy)
        self.assertNotRegex(deploy, r"(?m)^\s*push:")
        self.assertIn("refs/heads/main", deploy)
        self.assertIn("environment: production", deploy)
        self.assertIn("needs: verify", deploy)
        self.assertIn("node-version: 22.23.5", deploy)
        self.assertIn("npx --yes wrangler@4.166.0 pages deploy site --project-name=belf-documentation --branch=main", deploy)
        self.assertIn("secrets.CLOUDFLARE_API_TOKEN", deploy)
        self.assertIn("secrets.CLOUDFLARE_ACCOUNT_ID", deploy)

        self.assertIn("e3d8b8142a65f19d3ac4bdfa0108c8641df6eb12", release)
        self.assertIn("d8ef2b416a1f9a6c350a2d6c3f3dd4da474f09224e6f721ded3781d86fe5703e", release)
        self.assertIn("50fb628110b8e4135cb37de534fd8341a002d2e75563f61e9e78f16f6dbd8db7", release)
        self.assertEqual(check_release_lock(ROOT), [])


if __name__ == "__main__":
    unittest.main()

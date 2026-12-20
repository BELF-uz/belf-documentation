from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.check_docs import (
    check_examples,
    check_generated,
    check_links,
    check_navigation,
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
            (docs / "index.md").write_text(
                f"# Bad\n\n`{token}`\n\nAuthorization: Bearer copied-production-value\n",
                "utf-8",
            )

            messages = "\n".join(str(item) for item in check_secrets(root))
            self.assertIn("integration token", messages)
            self.assertIn("unsafe Authorization", messages)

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

    def test_repository_passes_the_combined_offline_checker(self) -> None:
        self.assertEqual(run_checks(ROOT), [])


if __name__ == "__main__":
    unittest.main()

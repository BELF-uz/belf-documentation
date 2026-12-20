from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

from scripts.generate_postman import POSTMAN_FILE, build_postman, generate_postman
from scripts.generate_reference import API_DIRECTORY, DOWNLOAD_OPENAPI, generate_reference, iter_operations, render_operation
from scripts.sync_contract import EXPECTED_OPERATION_IDS, load_locked_contract


ROOT = Path(__file__).resolve().parents[1]


class ReferenceGeneratorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.api, _, _ = load_locked_contract(ROOT)

    def test_renders_one_contract_derived_page_per_operation(self) -> None:
        operations = list(iter_operations(self.api))
        self.assertEqual({operation[2]["operationId"] for operation in operations}, set(EXPECTED_OPERATION_IDS))

        for method, path, operation in operations:
            page = render_operation(method, path, operation, self.api["components"])
            self.assertIn(f"`{method.upper()}`", page)
            self.assertIn(f"`{path}`", page)
            for status in operation["responses"]:
                self.assertIn(f"`{status}`", page)
            self.assertIn("../reference/errors.md", page)

            body = operation.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema")
            if body:
                for field in body.get("required", []):
                    self.assertRegex(page, rf"\| `{field}` \|[^\n]*\| да \|")

    def test_renders_pagination_idempotency_and_safe_examples(self) -> None:
        pages = {
            operation["operationId"]: render_operation(method, path, operation, self.api["components"])
            for method, path, operation in iter_operations(self.api)
        }
        for operation_id in ("list_projects", "list_project_members", "list_tasks"):
            self.assertIn("nextCursor", pages[operation_id])
            self.assertIn("cursor", pages[operation_id])
        for operation_id in ("create_task", "update_task", "add_task_comment"):
            self.assertIn("Idempotency-Key", pages[operation_id])
        self.assertIn("2026-12-31T12:00:00Z", pages["create_task"])
        self.assertIn('"description": null', pages["create_task"])

    def test_generation_is_byte_stable_and_openapi_download_is_exact(self) -> None:
        generate_reference(ROOT)
        first = {path.name: path.read_bytes() for path in sorted((ROOT / API_DIRECTORY).glob("*.md"))}
        generate_reference(ROOT)
        second = {path.name: path.read_bytes() for path in sorted((ROOT / API_DIRECTORY).glob("*.md"))}

        self.assertEqual(first, second)
        self.assertEqual(set(first), {f"{operation_id}.md" for operation_id in EXPECTED_OPERATION_IDS})
        self.assertEqual((ROOT / DOWNLOAD_OPENAPI).read_bytes(), (ROOT / "contracts/integrations-v1.openapi.json").read_bytes())


class PostmanGeneratorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.api, _, _ = load_locked_contract(ROOT)

    def test_collection_uses_bearer_variables_and_stable_write_keys(self) -> None:
        collection = build_postman(self.api)
        self.assertEqual(collection["auth"]["type"], "bearer")
        self.assertEqual(collection["auth"]["bearer"][0]["value"], "{{token}}")
        variables = {item["key"] for item in collection["variable"]}
        self.assertTrue({"baseUrl", "token", "projectId", "taskId", "assigneeId", "taskVersion"} <= variables)

        items = {item["name"]: item for item in collection["item"]}
        self.assertEqual(set(items), set(EXPECTED_OPERATION_IDS))
        for operation_id in ("create_task", "update_task", "add_task_comment"):
            request = items[operation_id]["request"]
            headers = {header["key"]: header["value"] for header in request["header"]}
            self.assertRegex(headers["Idempotency-Key"], r"^\{\{.+IdempotencyKey\}\}$")
            script = "\n".join(items[operation_id]["event"][0]["script"]["exec"])
            self.assertIn("if (!key)", script)
            self.assertNotIn("collectionVariables.unset", script)

        create_tests = "\n".join(items["create_task"]["event"][1]["script"]["exec"])
        update_tests = "\n".join(items["update_task"]["event"][1]["script"]["exec"])
        self.assertIn('collectionVariables.set("taskId"', create_tests)
        self.assertIn('collectionVariables.set("taskVersion"', create_tests)
        self.assertIn('collectionVariables.set("taskVersion"', update_tests)

    def test_postman_generation_is_byte_stable(self) -> None:
        generate_postman(ROOT)
        first = (ROOT / POSTMAN_FILE).read_bytes()
        generate_postman(ROOT)
        second = (ROOT / POSTMAN_FILE).read_bytes()

        self.assertEqual(first, second)
        document = json.loads(first)
        self.assertEqual(document["info"]["schema"], "https://schema.getpostman.com/json/collection/v2.1.0/collection.json")

    def test_generator_check_clis_run_from_repository_root(self) -> None:
        generate_reference(ROOT)
        generate_postman(ROOT)
        for script in ("scripts/generate_reference.py", "scripts/generate_postman.py"):
            result = subprocess.run(
                [sys.executable, script, "--check"],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()

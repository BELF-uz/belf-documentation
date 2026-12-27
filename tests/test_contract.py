from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from scripts.sync_contract import EXPECTED_OPERATION_IDS, load_locked_contract, openapi_sha


ROOT = Path(__file__).resolve().parents[1]


class ContractTests(unittest.TestCase):
    def test_contract_is_exactly_pinned(self) -> None:
        api, manifest, lock = load_locked_contract(ROOT)

        self.assertRegex(lock["ref"], r"^[0-9a-f]{40}$")
        self.assertEqual(lock["source"], "BELF-uz/belf-saas")
        self.assertEqual(lock["apiMajor"], 1)
        self.assertEqual(lock["apiVersion"], "1.0.0")
        self.assertEqual(api["info"]["version"], lock["apiVersion"])
        self.assertEqual(manifest["apiMajor"], lock["apiMajor"])
        self.assertEqual(manifest["apiVersion"], lock["apiVersion"])
        self.assertEqual(openapi_sha(api), lock["openapiSha256"])
        self.assertEqual(lock["openapiSha256"], manifest["openapiSha256"])

    def test_contract_exposes_only_the_seven_public_operations(self) -> None:
        api, _, _ = load_locked_contract(ROOT)
        operations = {
            operation["operationId"]
            for path_item in api["paths"].values()
            for operation in path_item.values()
            if isinstance(operation, dict) and "operationId" in operation
        }

        self.assertEqual(operations, set(EXPECTED_OPERATION_IDS))
        self.assertEqual(len(operations), 7)
        self.assertFalse(any(re.search(r"token|integration", path, re.IGNORECASE) for path in api["paths"]))

    def test_member_contract_does_not_disclose_email(self) -> None:
        api, _, _ = load_locked_contract(ROOT)
        member_schema = api["components"]["schemas"]["ProjectMemberSummary"]

        self.assertNotIn('"email"', json.dumps(member_schema).lower())


if __name__ == "__main__":
    unittest.main()

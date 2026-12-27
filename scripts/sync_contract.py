#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


CONTRACT_FILE = "integrations-v1.openapi.json"
MANIFEST_FILE = "integrations-v1.manifest.json"
LOCK_FILE = "contract.lock.json"
EXPECTED_SOURCE = "BELF-uz/belf-saas"
EXPECTED_OPERATION_IDS = (
    "get_integration_context",
    "list_projects",
    "list_project_members",
    "list_tasks",
    "create_task",
    "update_task",
    "add_task_comment",
)
FULL_SHA = re.compile(r"^[0-9a-f]{40}$")


def json_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def openapi_sha(api: dict[str, Any]) -> str:
    return hashlib.sha256(json_bytes(api)).hexdigest()


def _load_json(data: bytes, label: str) -> dict[str, Any]:
    try:
        value = json.loads(data)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError(f"{label} is not valid UTF-8 JSON") from error
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be a JSON object")
    return value


def _operation_ids(api: dict[str, Any]) -> set[str]:
    result: set[str] = set()
    for path_item in api.get("paths", {}).values():
        if not isinstance(path_item, dict):
            continue
        for operation in path_item.values():
            if isinstance(operation, dict) and isinstance(operation.get("operationId"), str):
                result.add(operation["operationId"])
    return result


def validate_contract(
    openapi_data: bytes,
    manifest_data: bytes,
    *,
    ref: str,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    if not FULL_SHA.fullmatch(ref):
        raise ValueError("ref must be a full lowercase 40-character commit SHA")

    api = _load_json(openapi_data, "OpenAPI contract")
    manifest = _load_json(manifest_data, "contract manifest")
    if api.get("openapi") != "3.1.0" or not isinstance(api.get("paths"), dict):
        raise ValueError("OpenAPI contract must be an OpenAPI 3.1 document")
    if manifest.get("contract") != "belf.integrations" or manifest.get("generatedBy") != "belf-saas":
        raise ValueError("contract manifest identity is invalid")
    if manifest.get("apiMajor") != 1 or manifest.get("apiVersion") != "1.0.0":
        raise ValueError("only integrations API 1.0.0 is supported")
    if api.get("info", {}).get("version") != manifest["apiVersion"]:
        raise ValueError("OpenAPI and manifest versions do not match")

    digest = hashlib.sha256(openapi_data).hexdigest()
    if manifest.get("openapiSha256") != digest:
        raise ValueError("OpenAPI SHA-256 does not match the manifest")
    if _operation_ids(api) != set(EXPECTED_OPERATION_IDS):
        raise ValueError("OpenAPI operation set does not match integrations v1")

    canonical_digest = openapi_sha(api)
    if canonical_digest != digest:
        raise ValueError("OpenAPI JSON is not in canonical committed form")

    lock = {
        "apiMajor": manifest["apiMajor"],
        "apiVersion": manifest["apiVersion"],
        "openapiSha256": digest,
        "ref": ref,
        "source": EXPECTED_SOURCE,
    }
    return api, manifest, lock


def load_locked_contract(root: Path) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    contract_dir = root / "contracts"
    openapi_data = (contract_dir / CONTRACT_FILE).read_bytes()
    manifest_data = (contract_dir / MANIFEST_FILE).read_bytes()
    lock = _load_json((contract_dir / LOCK_FILE).read_bytes(), "contract lock")
    ref = lock.get("ref")
    if not isinstance(ref, str):
        raise ValueError("contract lock ref is missing")
    api, manifest, expected_lock = validate_contract(openapi_data, manifest_data, ref=ref)
    if lock != expected_lock:
        raise ValueError("contract lock does not match the vendored contract")
    return api, manifest, lock


class SameHostRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, file_pointer, code, message, headers, new_url):  # type: ignore[no-untyped-def]
        old_host = urllib.parse.urlparse(request.full_url).hostname
        new_host = urllib.parse.urlparse(new_url).hostname
        if old_host != new_host:
            raise ValueError("contract download redirect changed host")
        return super().redirect_request(request, file_pointer, code, message, headers, new_url)


def _download(repo: str, ref: str, filename: str) -> bytes:
    if repo != EXPECTED_SOURCE:
        raise ValueError(f"repo must be {EXPECTED_SOURCE}")
    quoted_ref = urllib.parse.quote(ref, safe="")
    url = f"https://raw.githubusercontent.com/{repo}/{quoted_ref}/contracts/{filename}"
    request = urllib.request.Request(url, headers={"User-Agent": "belf-documentation-contract-sync/1"})
    with urllib.request.build_opener(SameHostRedirectHandler).open(request, timeout=20) as response:
        if response.status != 200:
            raise ValueError(f"contract download failed with HTTP {response.status}")
        return response.read()


def sync_contract(root: Path, *, source_dir: Path | None, repo: str | None, ref: str) -> None:
    if not FULL_SHA.fullmatch(ref) or ref == "main":
        raise ValueError("ref must be a full lowercase 40-character commit SHA, never a branch")
    if (source_dir is None) == (repo is None):
        raise ValueError("choose exactly one of --source-dir or --repo")

    if source_dir is not None:
        source_contracts = source_dir.resolve() / "contracts"
        openapi_data = (source_contracts / CONTRACT_FILE).read_bytes()
        manifest_data = (source_contracts / MANIFEST_FILE).read_bytes()
    else:
        openapi_data = _download(repo or "", ref, CONTRACT_FILE)
        manifest_data = _download(repo or "", ref, MANIFEST_FILE)

    api, manifest, lock = validate_contract(openapi_data, manifest_data, ref=ref)
    destination = root / "contracts"
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="belf-contract-", dir=root) as temporary:
        staging_root = Path(temporary)
        staged = staging_root / "contracts"
        staged.mkdir()
        (staged / CONTRACT_FILE).write_bytes(json_bytes(api))
        (staged / MANIFEST_FILE).write_bytes(json_bytes(manifest))
        (staged / LOCK_FILE).write_bytes(json_bytes(lock))
        load_locked_contract(staging_root)
        for filename in (CONTRACT_FILE, MANIFEST_FILE, LOCK_FILE):
            os.replace(staged / filename, destination / filename)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Pin the exact BELF integrations v1 contract")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--source-dir", type=Path)
    source.add_argument("--repo")
    parser.add_argument("--ref", required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    sync_contract(Path(__file__).resolve().parents[1], source_dir=args.source_dir, repo=args.repo, ref=args.ref)


if __name__ == "__main__":
    main()

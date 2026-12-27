#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.generate_reference import example_for_schema, iter_operations, resolve_schema
from scripts.sync_contract import load_locked_contract


POSTMAN_FILE = Path("docs/downloads/belf-integrations-v1.postman_collection.json")
POSTMAN_SCHEMA = "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
WRITE_VARIABLES = {
    "create_task": "createTaskIdempotencyKey",
    "update_task": "updateTaskIdempotencyKey",
    "add_task_comment": "addTaskCommentIdempotencyKey",
}


def _postman_path(path: str) -> str:
    return path.replace("{projectId}", "{{projectId}}").replace("{taskId}", "{{taskId}}")


def _request_body(operation_id: str, operation: dict[str, Any], components: dict[str, Any]) -> str | None:
    schema = (
        operation.get("requestBody", {})
        .get("content", {})
        .get("application/json", {})
        .get("schema")
    )
    if not isinstance(schema, dict):
        return None
    value = example_for_schema(resolve_schema(schema, components), components)
    if operation_id == "create_task":
        value["assigneeId"] = "{{assigneeId}}"
    if operation_id == "update_task":
        value = {"version": "{{taskVersion}}", "status": "IN_PROGRESS"}
    raw = json.dumps(value, ensure_ascii=False, indent=2)
    return raw.replace('"{{taskVersion}}"', "{{taskVersion}}")


def _prerequest_event(variable_name: str) -> dict[str, Any]:
    return {
        "listen": "prerequest",
        "script": {
            "type": "text/javascript",
            "exec": [
                f'const variableName = "{variable_name}";',
                "const key = pm.collectionVariables.get(variableName);",
                "if (!key) {",
                '  pm.collectionVariables.set(variableName, pm.variables.replaceIn("{{$guid}}"));',
                "}",
            ],
        },
    }


def _test_event(operation_id: str, statuses: list[int]) -> dict[str, Any]:
    lines = [
        f"const documentedStatuses = {json.dumps(statuses)};",
        'pm.test("HTTP status is documented", () => {',
        "  pm.expect(documentedStatuses).to.include(pm.response.code);",
        "});",
    ]
    if operation_id in {"create_task", "update_task"}:
        lines.extend(
            [
                "if (pm.response.code >= 200 && pm.response.code < 300) {",
                "  const body = pm.response.json();",
            ]
        )
        if operation_id == "create_task":
            lines.append('  pm.collectionVariables.set("taskId", body.id);')
        lines.extend(
            [
                '  pm.collectionVariables.set("taskVersion", String(body.version));',
                "}",
            ]
        )
    return {"listen": "test", "script": {"type": "text/javascript", "exec": lines}}


def _postman_item(
    method: str,
    path: str,
    operation: dict[str, Any],
    components: dict[str, Any],
) -> dict[str, Any]:
    operation_id = operation["operationId"]
    rendered_path = _postman_path(path)
    query = []
    headers = []
    for parameter in operation.get("parameters", []):
        if parameter["in"] == "query":
            query.append(
                {
                    "key": parameter["name"],
                    "value": "50" if parameter["name"] == "limit" else "",
                    "disabled": not bool(parameter.get("required")),
                }
            )
    if operation_id in WRITE_VARIABLES:
        headers.append({"key": "Idempotency-Key", "value": f"{{{{{WRITE_VARIABLES[operation_id]}}}}}", "type": "text"})

    body = _request_body(operation_id, operation, components)
    request: dict[str, Any] = {
        "method": method.upper(),
        "header": headers,
        "url": {
            "raw": f"{{{{baseUrl}}}}{rendered_path}",
            "host": ["{{baseUrl}}"],
            "path": [part for part in rendered_path.strip("/").split("/") if part],
        },
        "description": operation.get("description", ""),
    }
    if query:
        request["url"]["query"] = query
    if body is not None:
        headers.append({"key": "Content-Type", "value": "application/json", "type": "text"})
        request["body"] = {"mode": "raw", "raw": body, "options": {"raw": {"language": "json"}}}

    statuses = [int(status) for status in operation["responses"]]
    events = []
    if operation_id in WRITE_VARIABLES:
        events.append(_prerequest_event(WRITE_VARIABLES[operation_id]))
    events.append(_test_event(operation_id, statuses))
    return {"name": operation_id, "event": events, "request": request, "response": []}


def build_postman(openapi: dict[str, Any]) -> dict[str, Any]:
    variables = [
        {"key": "baseUrl", "value": openapi["servers"][0]["url"], "type": "string"},
        {"key": "token", "value": "", "type": "string"},
        {"key": "projectId", "value": "project_demo", "type": "string"},
        {"key": "taskId", "value": "task_demo", "type": "string"},
        {"key": "assigneeId", "value": "actor_demo", "type": "string"},
        {"key": "taskVersion", "value": "1", "type": "string"},
    ]
    variables.extend({"key": value, "value": "", "type": "string"} for value in WRITE_VARIABLES.values())
    return {
        "info": {
            "_postman_id": "25ddc879-909e-4ca7-9a4c-08678bc850f4",
            "name": "BELF Integrations API v1",
            "description": "Generated from the locked BELF integrations OpenAPI contract.",
            "schema": POSTMAN_SCHEMA,
        },
        "auth": {"type": "bearer", "bearer": [{"key": "token", "value": "{{token}}", "type": "string"}]},
        "variable": variables,
        "item": [
            _postman_item(method, path, operation, openapi["components"])
            for method, path, operation in iter_operations(openapi)
        ],
    }


def _serialized(collection: dict[str, Any]) -> bytes:
    return (json.dumps(collection, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False) as handle:
        temporary = Path(handle.name)
        handle.write(data)
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def generate_postman(root: Path, *, check: bool = False) -> None:
    openapi, _, _ = load_locked_contract(root)
    destination = root / POSTMAN_FILE
    expected = _serialized(build_postman(openapi))
    if check:
        if not destination.is_file() or destination.read_bytes() != expected:
            raise RuntimeError(f"generated file is stale: {destination}")
        return
    _atomic_write(destination, expected)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a Postman collection from locked OpenAPI")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    generate_postman(Path(__file__).resolve().parents[1], check=args.check)


if __name__ == "__main__":
    main()

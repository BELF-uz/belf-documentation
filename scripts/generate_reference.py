#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.sync_contract import CONTRACT_FILE, load_locked_contract


API_DIRECTORY = Path("docs/api")
DOWNLOAD_OPENAPI = Path("docs/downloads/integrations-v1.openapi.json")
HTTP_METHODS = ("get", "post", "put", "patch", "delete")
TITLES = {
    "get_integration_context": "Текущий контекст интеграции",
    "list_projects": "Доступные проекты",
    "list_project_members": "Участники проекта",
    "list_tasks": "Задачи проекта",
    "create_task": "Создать задачу",
    "update_task": "Изменить задачу",
    "add_task_comment": "Добавить комментарий",
}
INTRODUCTIONS = {
    "get_integration_context": "Возвращает владельца токена, организацию, действующие scopes и срок действия.",
    "list_projects": "Возвращает проекты, в которых владелец токена является активным участником.",
    "list_project_members": "Возвращает активных участников видимого проекта без персонального email.",
    "list_tasks": "Возвращает задачи проекта и поддерживает поиск по заголовку или точному ключу.",
    "create_task": "Создаёт одну задачу в видимом проекте. Приоритет по умолчанию — `MEDIUM`.",
    "update_task": "Изменяет переданные поля, только если `version` остаётся актуальной.",
    "add_task_comment": "Добавляет комментарий к видимой задаче от имени владельца токена.",
}


def iter_operations(api: dict[str, Any]) -> Iterator[tuple[str, str, dict[str, Any]]]:
    for path, path_item in api["paths"].items():
        for method in HTTP_METHODS:
            operation = path_item.get(method)
            if isinstance(operation, dict) and isinstance(operation.get("operationId"), str):
                yield method, path, operation


def _resolve_ref(reference: str, components: dict[str, Any]) -> dict[str, Any]:
    prefix = "#/components/"
    if not reference.startswith(prefix):
        raise ValueError(f"only local component refs are supported: {reference}")
    current: Any = components
    for part in reference[len(prefix):].split("/"):
        current = current[part.replace("~1", "/").replace("~0", "~")]
    if not isinstance(current, dict):
        raise ValueError(f"component ref is not an object: {reference}")
    return current


def resolve_schema(schema: dict[str, Any], components: dict[str, Any]) -> dict[str, Any]:
    if "$ref" not in schema:
        return schema
    resolved = dict(_resolve_ref(schema["$ref"], components))
    resolved.update({key: value for key, value in schema.items() if key != "$ref"})
    return resolved


def schema_type(schema: dict[str, Any], components: dict[str, Any]) -> str:
    schema = resolve_schema(schema, components)
    if "anyOf" in schema:
        values = [schema_type(item, components) for item in schema["anyOf"]]
        return " / ".join(dict.fromkeys(values))
    value = schema.get("type", "object")
    if isinstance(value, list):
        return " / ".join(value)
    if value == "array":
        return f"array<{schema_type(schema.get('items', {}), components)}>"
    return str(value)


def schema_constraints(schema: dict[str, Any], components: dict[str, Any]) -> str:
    schema = resolve_schema(schema, components)
    if "anyOf" in schema:
        constraints = [schema_constraints(item, components) for item in schema["anyOf"]]
        return "; ".join(item for item in dict.fromkeys(constraints) if item) or "—"
    values: list[str] = []
    if schema.get("format"):
        values.append(str(schema["format"]))
    if schema.get("enum"):
        values.append("enum: " + ", ".join(f"`{item}`" for item in schema["enum"]))
    for key, label in (
        ("minLength", "minLength"),
        ("maxLength", "maxLength"),
        ("minimum", "minimum"),
        ("exclusiveMinimum", "exclusiveMinimum"),
        ("maximum", "maximum"),
        ("minProperties", "minProperties"),
    ):
        if key in schema:
            values.append(f"{label}: `{schema[key]}`")
    types = schema.get("type")
    if types == "null" or isinstance(types, list) and "null" in types:
        values.append("nullable")
    return "; ".join(values) or "—"


def _example_string(name: str) -> str:
    return {
        "actorId": "actor_demo",
        "organizationId": "org_demo",
        "projectId": "project_demo",
        "taskId": "task_demo",
        "id": "resource_demo",
        "key": "BELF-42",
        "title": "Подготовить релиз",
        "body": "Готово к проверке",
        "displayName": "Тестовый пользователь",
        "name": "Демо-проект",
        "requestId": "request_demo",
        "message": "Описание ошибки",
    }.get(name, "example")


def example_for_schema(schema: dict[str, Any], components: dict[str, Any], name: str = "value") -> Any:
    schema = resolve_schema(schema, components)
    if "anyOf" in schema:
        choices = [resolve_schema(item, components) for item in schema["anyOf"]]
        if name in {"description", "assigneeId"} and any(item.get("type") == "null" for item in choices):
            return None
        choice = next((item for item in choices if item.get("type") != "null"), choices[0])
        return example_for_schema(choice, components, name)
    schema_types = schema.get("type")
    if isinstance(schema_types, list):
        if name == "nextCursor" and "null" in schema_types:
            return None
        schema = dict(schema)
        schema["type"] = next(item for item in schema_types if item != "null")
    if schema.get("enum"):
        return schema["enum"][0]
    if schema.get("format") == "date-time":
        return "2026-12-31T12:00:00Z"
    value_type = schema.get("type", "object")
    if value_type == "null":
        return None
    if value_type == "integer":
        return 1
    if value_type == "number":
        return 1.0
    if value_type == "boolean":
        return True
    if value_type == "array":
        return [example_for_schema(schema.get("items", {}), components, name)]
    if value_type == "object":
        return {
            property_name: example_for_schema(property_schema, components, property_name)
            for property_name, property_schema in schema.get("properties", {}).items()
        }
    return _example_string(name)


def _table_row(name: str, location: str, required: bool, schema: dict[str, Any], components: dict[str, Any]) -> str:
    return (
        f"| `{name}` | {location} | {schema_type(schema, components)} | "
        f"{'да' if required else 'нет'} | {schema_constraints(schema, components)} |"
    )


def render_operation(
    method: str,
    path: str,
    operation: dict[str, Any],
    components: dict[str, Any],
) -> str:
    operation_id = operation["operationId"]
    lines = [
        f"# {TITLES[operation_id]}",
        "",
        f'<span class="verb {method}">{method.upper()}</span> '
        f'<code class="endpoint">{path}</code>',
        "",
        f"Метод: `{method.upper()}`. Путь: `{path}`.",
        "",
        INTRODUCTIONS[operation_id],
        "",
        f"Идентификатор операции: `{operation_id}`.",
        "",
        "## Параметры",
        "",
        "| Имя | Где | Тип | Обязательный | Ограничения |",
        "| --- | --- | --- | --- | --- |",
    ]
    parameters = operation.get("parameters", [])
    if parameters:
        for parameter in parameters:
            lines.append(
                _table_row(
                    parameter["name"],
                    parameter["in"],
                    bool(parameter.get("required")),
                    parameter.get("schema", {}),
                    components,
                )
            )
    else:
        lines.append("| — | — | — | — | — |")

    request_schema = (
        operation.get("requestBody", {})
        .get("content", {})
        .get("application/json", {})
        .get("schema")
    )
    if isinstance(request_schema, dict):
        request_schema = resolve_schema(request_schema, components)
        required_fields = set(request_schema.get("required", []))
        lines.extend(
            [
                "",
                "## JSON body",
                "",
                "| Поле | Тип | Обязательный | Ограничения |",
                "| --- | --- | --- | --- |",
            ]
        )
        for name, schema in request_schema.get("properties", {}).items():
            lines.append(
                f"| `{name}` | {schema_type(schema, components)} | "
                f"{'да' if name in required_fields else 'нет'} | {schema_constraints(schema, components)} |"
            )
        example = example_for_schema(request_schema, components)
        lines.extend(
            [
                "",
                "### Пример тела",
                "",
                "```json",
                json.dumps(example, ensure_ascii=False, indent=2),
                "```",
            ]
        )

    if any(parameter.get("name") == "cursor" for parameter in parameters):
        lines.extend(
            [
                "",
                "## Пагинация",
                "",
                "Передайте возвращённый `nextCursor` как следующий `cursor`. Значение непрозрачно; "
                "не разбирайте и не изменяйте его. `null` означает конец списка.",
            ]
        )
    if any(parameter.get("name") == "Idempotency-Key" for parameter in parameters):
        lines.extend(
            [
                "",
                "## Идемпотентность",
                "",
                "`Idempotency-Key` — UUID одной логической записи. При безопасном повторе отправляйте "
                "тот же UUID и неизменённый запрос.",
            ]
        )

    lines.extend(
        [
            "",
            "## Ответы",
            "",
            "| HTTP status | Описание | Схема |",
            "| --- | --- | --- |",
        ]
    )
    for status, response in operation["responses"].items():
        response = resolve_schema(response, components)
        response_schema = response.get("content", {}).get("application/json", {}).get("schema", {})
        response_type = schema_type(response_schema, components) if response_schema else "без тела"
        description = str(response.get("description", "—")).replace("|", "\\|")
        lines.append(f"| `{status}` | {description} | {response_type} |")

    success = next((response for status, response in operation["responses"].items() if str(status).startswith("2")), None)
    if isinstance(success, dict):
        success = resolve_schema(success, components)
        success_schema = success.get("content", {}).get("application/json", {}).get("schema")
        if isinstance(success_schema, dict):
            lines.extend(
                [
                    "",
                    "### Пример успешного ответа",
                    "",
                    "```json",
                    json.dumps(example_for_schema(success_schema, components), ensure_ascii=False, indent=2),
                    "```",
                ]
            )

    lines.extend(
        [
            "",
            "Все ошибочные ответы используют стабильный envelope. См. [каталог ошибок](../reference/errors.md).",
            "",
        ]
    )
    return "\n".join(lines)


def _atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False) as handle:
        temporary = Path(handle.name)
        handle.write(data)
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _verify(path: Path, expected: bytes) -> None:
    if not path.is_file() or path.read_bytes() != expected:
        raise RuntimeError(f"generated file is stale: {path}")


def generate_reference(root: Path, *, check: bool = False) -> None:
    api, _, _ = load_locked_contract(root)
    pages = {
        root / API_DIRECTORY / f"{operation['operationId']}.md": render_operation(
            method, path, operation, api["components"]
        ).encode("utf-8")
        for method, path, operation in iter_operations(api)
    }
    contract_bytes = (root / "contracts" / CONTRACT_FILE).read_bytes()
    outputs = {**pages, root / DOWNLOAD_OPENAPI: contract_bytes}
    if check:
        for path, expected in outputs.items():
            _verify(path, expected)
        actual_pages = {path.name for path in (root / API_DIRECTORY).glob("*.md")}
        expected_pages = {path.name for path in pages}
        if actual_pages != expected_pages:
            raise RuntimeError("generated API page set is stale")
        return
    for path, data in outputs.items():
        _atomic_write(path, data)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate API Markdown from the locked OpenAPI contract")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    generate_reference(Path(__file__).resolve().parents[1], check=args.check)


if __name__ == "__main__":
    main()

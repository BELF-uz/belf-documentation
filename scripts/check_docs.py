#!/usr/bin/env python3
from __future__ import annotations

import re
import subprocess
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable
from urllib.parse import unquote, urlsplit

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import yaml
from openapi_spec_validator import validate

from scripts.generate_postman import generate_postman
from scripts.generate_reference import generate_reference
from scripts.sync_contract import load_locked_contract


TOKEN_PATTERN = re.compile(r"belf_int_v1_[A-Za-z0-9_-]{43}")
AUTHORIZATION_PATTERN = re.compile(r"Authorization:\s*Bearer\s+([^\s\"'`\\]+)", re.IGNORECASE)
SAFE_AUTHORIZATION_VALUES = {"$BELF_TOKEN", "${BELF_TOKEN}", "{{token}}", "belf_int_v1_REDACTED"}
MARKDOWN_LINK = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
FENCED_BASH = re.compile(r"```(?:bash|sh|shell)\n(.*?)\n```", re.DOTALL | re.IGNORECASE)
WRITE_CURL = re.compile(r"(?:-X|--request)\s+(?:POST|PATCH)\b", re.IGNORECASE)
UUID_ASSIGNMENT = re.compile(
    r"\bBELF_REQUEST_ID\s*=\s*[\"']([0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12})[\"']",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    message: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.message}"


def _relative(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _config(root: Path) -> dict:
    path = root / "mkdocs.yml"
    if not path.is_file():
        return {}
    value = yaml.safe_load(path.read_text("utf-8"))
    return value if isinstance(value, dict) else {}


def _exclude_patterns(root: Path) -> tuple[str, ...]:
    value = _config(root).get("exclude_docs", "")
    if isinstance(value, str):
        return tuple(line.strip().rstrip("/") for line in value.splitlines() if line.strip())
    if isinstance(value, list):
        return tuple(str(item).strip().rstrip("/") for item in value if str(item).strip())
    return ()


def _is_excluded(root: Path, path: Path) -> bool:
    relative = path.relative_to(root / "docs").as_posix()
    return any(relative == pattern or relative.startswith(f"{pattern}/") for pattern in _exclude_patterns(root))


def _markdown_files(root: Path, *, public_only: bool = True) -> list[Path]:
    docs = root / "docs"
    if not docs.is_dir():
        return []
    files = sorted(docs.rglob("*.md"))
    if public_only:
        files = [path for path in files if not _is_excluded(root, path)]
    return files


def _line(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def _slug(value: str) -> str:
    value = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", value)
    value = re.sub(r"[`*_~]", "", value)
    normalized = unicodedata.normalize("NFKC", value).strip().lower()
    normalized = "".join(character for character in normalized if character.isalnum() or character in " -_")
    return re.sub(r"[-\s]+", "-", normalized).strip("-")


def _anchors(path: Path) -> set[str]:
    anchors: set[str] = set()
    counts: dict[str, int] = {}
    for line in path.read_text("utf-8").splitlines():
        explicit = re.search(r"\{#([^}]+)\}\s*$", line)
        if explicit:
            anchors.add(explicit.group(1))
        heading = re.match(r"^#{1,6}\s+(.+?)\s*#*\s*$", line)
        if not heading:
            continue
        base = _slug(re.sub(r"\s*\{#[^}]+\}\s*$", "", heading.group(1)))
        count = counts.get(base, 0)
        counts[base] = count + 1
        anchors.add(base if count == 0 else f"{base}_{count}")
    return anchors


def check_links(root: Path) -> list[Finding]:
    findings: list[Finding] = []
    docs_root = (root / "docs").resolve()
    for source in _markdown_files(root):
        text = source.read_text("utf-8")
        for match in MARKDOWN_LINK.finditer(text):
            raw = match.group(1).strip()
            if raw.startswith("<") and raw.endswith(">"):
                raw = raw[1:-1]
            raw = raw.split(maxsplit=1)[0]
            parsed = urlsplit(raw)
            if parsed.scheme or raw.startswith("//"):
                continue
            target_text = unquote(parsed.path)
            target = source if not target_text else (source.parent / target_text).resolve()
            line = _line(text, match.start())
            if target.is_dir():
                target = target / "index.md"
            if not target.exists():
                findings.append(Finding(_relative(root, source), line, f"broken local link: {raw}"))
                continue
            try:
                target.relative_to(docs_root)
            except ValueError:
                findings.append(Finding(_relative(root, source), line, f"local link escapes docs/: {raw}"))
                continue
            if parsed.fragment and target.suffix.lower() == ".md" and parsed.fragment not in _anchors(target):
                findings.append(Finding(_relative(root, source), line, f"missing local anchor: {parsed.fragment}"))
    return findings


def _nav_paths(value: object) -> set[str]:
    if isinstance(value, str):
        return {value}
    if isinstance(value, list):
        return set().union(*(_nav_paths(item) for item in value)) if value else set()
    if isinstance(value, dict):
        return set().union(*(_nav_paths(item) for item in value.values())) if value else set()
    return set()


def check_navigation(root: Path) -> list[Finding]:
    config_path = root / "mkdocs.yml"
    config = _config(root)
    if "nav" not in config:
        return [Finding(_relative(root, config_path), 1, "mkdocs nav is missing")]
    configured = _nav_paths(config["nav"])
    findings = []
    for path in _markdown_files(root):
        relative = path.relative_to(root / "docs").as_posix()
        if relative not in configured:
            findings.append(Finding(_relative(root, path), 1, "public Markdown page is missing from mkdocs nav"))
    return findings


def _repository_files(root: Path) -> list[Path]:
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    if result.returncode == 0:
        candidates = [root / value.decode("utf-8") for value in result.stdout.split(b"\0") if value]
    else:
        candidates = list(root.rglob("*"))
    ignored_parts = {".git", ".venv", "venv", "env", "site"}
    return sorted(
        path
        for path in candidates
        if path.is_file() and not any(part in ignored_parts for part in path.relative_to(root).parts)
    )


def check_secrets(root: Path) -> list[Finding]:
    findings: list[Finding] = []
    for path in _repository_files(root):
        data = path.read_bytes()
        if b"\0" in data:
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            continue
        for match in TOKEN_PATTERN.finditer(text):
            findings.append(Finding(_relative(root, path), _line(text, match.start()), "real-shape BELF integration token"))
        for match in AUTHORIZATION_PATTERN.finditer(text):
            value = match.group(1).rstrip(",.;)")
            if value not in SAFE_AUTHORIZATION_VALUES:
                findings.append(Finding(_relative(root, path), _line(text, match.start()), "unsafe Authorization bearer value"))
    return findings


def check_examples(root: Path) -> list[Finding]:
    findings: list[Finding] = []
    for path in _markdown_files(root):
        text = path.read_text("utf-8")
        for match in FENCED_BASH.finditer(text):
            block = match.group(1)
            write_count = len(WRITE_CURL.findall(block))
            if write_count and "Idempotency-Key" not in block:
                findings.append(
                    Finding(_relative(root, path), _line(text, match.start()), "write curl example is missing Idempotency-Key")
                )
            assigned = UUID_ASSIGNMENT.findall(block)
            if write_count >= 2 and len(set(assigned)) > 1:
                findings.append(
                    Finding(_relative(root, path), _line(text, match.start()), "retry changes UUID instead of reusing it")
                )
    return findings


def check_generated(root: Path) -> list[Finding]:
    findings: list[Finding] = []
    try:
        generate_reference(root, check=True)
    except (OSError, RuntimeError, ValueError) as error:
        findings.append(Finding("docs/api", 1, f"generated API/reference is stale: {error}"))
    try:
        generate_postman(root, check=True)
    except (OSError, RuntimeError, ValueError) as error:
        findings.append(Finding("docs/downloads/belf-integrations-v1.postman_collection.json", 1, f"generated Postman is stale: {error}"))
    return findings


def check_contract(root: Path) -> list[Finding]:
    try:
        api, _, _ = load_locked_contract(root)
        validate(api)
    except Exception as error:  # validator exposes several exception classes
        return [Finding("contracts/integrations-v1.openapi.json", 1, f"locked OpenAPI is invalid: {error}")]
    return []


def check_release_lock(root: Path) -> list[Finding]:
    path = root / "docs/release-notes/integrations-v1.md"
    if not path.is_file():
        return [Finding(_relative(root, path), 1, "integrations v1 release note is missing")]
    text = path.read_text("utf-8")
    front_matter = re.match(r"^---\n(.*?)\n---\n", text, flags=re.DOTALL)
    if not front_matter:
        return [Finding(_relative(root, path), 1, "release note must contain YAML release lock")]
    try:
        metadata = yaml.safe_load(front_matter.group(1))
        _, _, lock = load_locked_contract(root)
    except (OSError, ValueError, yaml.YAMLError) as error:
        return [Finding(_relative(root, path), 1, f"release lock cannot be parsed: {error}")]
    if not isinstance(metadata, dict):
        return [Finding(_relative(root, path), 1, "release lock must be a mapping")]
    findings: list[Finding] = []
    expected = {
        "saasRef": lock["ref"],
        "apiVersion": lock["apiVersion"],
        "openapiSha256": lock["openapiSha256"],
    }
    for key, value in expected.items():
        if metadata.get(key) != value:
            findings.append(Finding(_relative(root, path), 2, f"release {key} differs from contract lock"))
    mcp_ref = metadata.get("mcpRef")
    if not isinstance(mcp_ref, str) or not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", mcp_ref):
        findings.append(Finding(_relative(root, path), 2, "release mcpRef must be a full Git object id"))
    return findings


def run_checks(root: Path) -> list[Finding]:
    checks: Iterable[list[Finding]] = (
        check_contract(root),
        check_release_lock(root),
        check_generated(root),
        check_navigation(root),
        check_links(root),
        check_secrets(root),
        check_examples(root),
    )
    return [finding for group in checks for finding in group]


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    findings = run_checks(root)
    for finding in findings:
        print(finding, file=sys.stderr)
    if findings:
        print(f"documentation check failed with {len(findings)} finding(s)", file=sys.stderr)
        return 1
    print("Documentation contract, generated files, links, examples and secrets are valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

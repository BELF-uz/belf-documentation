from __future__ import annotations

import re
import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
PRODUCT_PAGES = (
    "product/overview.md",
    "desktop/download-and-install.md",
    "desktop/update-and-support.md",
    "deployment/options.md",
)


def nav_paths(value: object) -> set[str]:
    if isinstance(value, str):
        return {value}
    if isinstance(value, list):
        return set().union(*(nav_paths(item) for item in value)) if value else set()
    if isinstance(value, dict):
        return set().union(*(nav_paths(item) for item in value.values())) if value else set()
    return set()


def page(relative: str) -> str:
    return (DOCS / relative).read_text("utf-8")


class ProductDocumentationTests(unittest.TestCase):
    def test_product_pages_exist_and_are_in_navigation(self) -> None:
        configured = nav_paths(yaml.safe_load((ROOT / "mkdocs.yml").read_text("utf-8"))["nav"])

        for relative in PRODUCT_PAGES:
            self.assertTrue((DOCS / relative).is_file(), relative)
            self.assertIn(relative, configured)

    def test_browser_core_and_optional_client_boundary_are_explicit(self) -> None:
        content = page("product/overview.md")
        normalized = " ".join(content.split())

        self.assertIn("BELF core работает в браузере без desktop client", normalized)
        self.assertIn("`employee-monitoring`", content)
        self.assertIn("может требовать установленный клиент", normalized)
        self.assertIn("не требуется устанавливать Rust, Cargo, Node.js или .NET SDK", normalized)

    def test_download_platform_and_support_facts_are_current(self) -> None:
        content = "\n".join(
            page(relative)
            for relative in (
                "desktop/download-and-install.md",
                "desktop/update-and-support.md",
            )
        )

        self.assertIn("https://belf.uz/download/", content)
        self.assertIn("https://github.com/BELF-uz/BELF-releases", content)
        self.assertNotIn("DRM-Digital-Revolution-Makers/BELF-releases", content)
        self.assertIn("BelfProctor-Client-2.0.2.exe", content)
        self.assertIn("SHA256SUMS.txt", content)
        self.assertIn("SHA-256", content)
        self.assertRegex(content, r"Windows[^\n]*мониторинга")
        self.assertRegex(content, r"Linux[^\n]*macOS[^\n]*огранич")
        self.assertIn("info@drm.it.com", content)

    def test_deployment_options_do_not_promise_a_fixed_cloud_vendor(self) -> None:
        content = page("deployment/options.md")
        normalized = " ".join(content.split())

        self.assertIn("managed cloud", content)
        self.assertIn("self-hosted", content)
        self.assertRegex(normalized, r"Конкретн\w* (?:облачн\w* )?провайдер и регион(?: \w+)? зависят")
        self.assertIsNone(re.search(r"\b(?:UzCloud|AWS)\b", content, flags=re.IGNORECASE))


if __name__ == "__main__":
    unittest.main()

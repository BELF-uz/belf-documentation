import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError
from urllib.parse import urlsplit

from scripts.check_public_site import DOWNLOADS, PAGES, check


class PublicSiteTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.site = Path(temp.name)
        self.content = {}
        for route in PAGES + DOWNLOADS:
            local = self.site / route.lstrip("/")
            if route.endswith("/"):
                local /= "index.html"
            local.parent.mkdir(parents=True, exist_ok=True)
            self.content[route] = route.encode()
            local.write_bytes(self.content[route])

    def fetch(self, url, timeout):
        route = urlsplit(url).path
        value = self.content[route]
        if isinstance(value, int):
            raise HTTPError(url, value, "unavailable", {}, None)
        response = BytesIO(value)
        response.status = 200
        return response

    def test_matching_release(self):
        self.assertEqual(check("https://docs.belf.uz/", self.site, self.fetch), [])

    def test_collects_missing_redirected_fallback_and_stale_assets(self):
        self.content[PAGES[1]] = 404
        self.content[PAGES[2]] = 302
        self.content[PAGES[3]] = self.content["/"]
        self.content[DOWNLOADS[0]] += b"x"
        failures = check("https://docs.belf.uz", self.site, self.fetch)
        self.assertEqual(len(failures), 4)
        for route in PAGES[1:] + DOWNLOADS[:1]:
            self.assertTrue(any(error.startswith(route + " ") for error in failures))

    def test_rejects_invalid_origin_before_request(self):
        for origin in ("http://example.org", "https://user@example.org", "https://example.org/path"):
            with self.assertRaises(ValueError):
                check(origin, self.site, self.fetch)

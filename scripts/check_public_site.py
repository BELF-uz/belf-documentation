"""Compare a Pages deployment to the local MkDocs build without changing it."""
import argparse
import hashlib
import sys
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener

SITE = Path(__file__).resolve().parents[1] / "site"
PAGES = ("/", "/developers/modules/overview/", "/admin/modules/troubleshooting/", "/mcp/remote/")
DOWNLOADS = ("/downloads/integrations-v1.openapi.json", "/downloads/belf-integrations-v1.postman_collection.json")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def check(origin, site, fetch):
    parts = urlsplit(origin)
    if parts.scheme != "https" or not parts.hostname or parts.username is not None or parts.path not in ("", "/") or parts.query or parts.fragment:
        raise ValueError("Expected an HTTPS origin without credentials, path or query")
    errors = []
    for route in PAGES + DOWNLOADS:
        local = site / route.lstrip("/")
        if route.endswith("/"):
            local /= "index.html"
        expected = local.read_bytes()
        try:
            with fetch(origin.rstrip("/") + route, timeout=12) as response:
                if response.status != 200:
                    errors.append(f"{route} HTTP {response.status}")
                    continue
                actual = response.read(len(expected) + 1)
                if actual != expected:
                    errors.append(f"{route} differs from build (expected SHA-256 {hashlib.sha256(expected).hexdigest()})")
        except (URLError, OSError) as exc:
            errors.append(f"{route} {exc}")
    return errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", default="https://docs.belf.uz")
    args = parser.parse_args()
    try:
        opener = build_opener(NoRedirect)
        opener.addheaders = [("User-Agent", "BELF-Docs-Release-Check/1.0")]
        failures = check(args.origin, SITE, opener.open)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    for failure in failures:
        print(failure, file=sys.stderr)
    sys.exit(bool(failures))

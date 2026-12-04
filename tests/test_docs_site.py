"""Validation tests for the static GitHub Pages documentation site in docs/."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from nibble_search.coding_agent import check_code

DOCS_DIR = Path(__file__).resolve().parent.parent / "docs"


class TestDocsSite(unittest.TestCase):
    def test_required_github_pages_files_exist(self) -> None:
        for name in (".nojekyll", "index.html", "styles.css", "app.js"):
            self.assertTrue((DOCS_DIR / name).is_file(), f"Missing docs/{name}")

    def test_html_css_js_pass_static_checks(self) -> None:
        html_src = (DOCS_DIR / "index.html").read_text(encoding="utf-8")
        css_src = (DOCS_DIR / "styles.css").read_text(encoding="utf-8")
        js_src = (DOCS_DIR / "app.js").read_text(encoding="utf-8")

        self.assertEqual(check_code(html_src, "index.html"), [])
        self.assertEqual(check_code(css_src, "styles.css"), [])
        self.assertEqual(check_code(js_src, "app.js"), [])

    def test_site_has_no_iframes_download_wrappers_external_cdns_or_unsafe_js(self) -> None:
        html_src = (DOCS_DIR / "index.html").read_text(encoding="utf-8").lower()
        js_src = (DOCS_DIR / "app.js").read_text(encoding="utf-8")

        # No iframe embedding or download-smuggling attributes/APIs
        self.assertNotIn("<iframe", html_src)
        self.assertIsNone(re.search(r"<a\b[^>]*\bdownload\b", html_src))
        self.assertNotIn("http://", html_src)
        self.assertNotIn("https://", html_src)
        self.assertNotIn("byte8b_dev", html_src)

        for forbidden_js in (
            "innerHTML",
            "outerHTML",
            "document.write",
            "eval(",
            "new Function",
            "createObjectURL",
            "new Blob",
            "fetch(",
            "XMLHttpRequest",
            "byte8b_dev",
        ):
            self.assertNotIn(forbidden_js, js_src)


if __name__ == "__main__":
    unittest.main()

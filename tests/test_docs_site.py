"""Validation tests for the static GitHub Pages site and Web Edition in docs/."""

from __future__ import annotations

import re
import shutil
import subprocess
import unittest
from pathlib import Path

from nibble_search.coding_agent import check_code

DOCS_DIR = Path(__file__).resolve().parent.parent / "docs"


class TestDocsSite(unittest.TestCase):
    def test_required_github_pages_files_exist(self) -> None:
        for name in (
            ".nojekyll",
            "index.html",
            "styles.css",
            "app.js",
            "app.html",
            "webapp.css",
            "webapp.js",
        ):
            self.assertTrue((DOCS_DIR / name).is_file(), f"Missing docs/{name}")

    def test_html_and_css_pass_static_checks(self) -> None:
        for name in ("index.html", "styles.css", "app.js", "app.html", "webapp.css"):
            src = (DOCS_DIR / name).read_text(encoding="utf-8")
            self.assertEqual(check_code(src, name), [], f"Diagnostics in docs/{name}")

    def test_js_files_pass_node_syntax_check(self) -> None:
        node = shutil.which("node")
        if node is None:
            self.skipTest("node is not installed")
        for name in ("app.js", "webapp.js"):
            proc = subprocess.run(
                [node, "--check", str(DOCS_DIR / name)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"docs/{name}: {proc.stderr}")

    def test_site_has_no_iframes_download_wrappers_external_cdns_or_unsafe_js(self) -> None:
        for html_name in ("index.html", "app.html"):
            html_src = (DOCS_DIR / html_name).read_text(encoding="utf-8").lower()
            self.assertNotIn("<iframe", html_src, html_name)
            self.assertIsNone(re.search(r"<a\b[^>]*\bdownload\b", html_src), html_name)
            self.assertIsNone(re.search(r"<(?:script|link)\b[^>]*https?://", html_src), html_name)
            self.assertNotIn("byte8b_dev", html_src, html_name)

        for js_name in ("app.js", "webapp.js"):
            js_src = (DOCS_DIR / js_name).read_text(encoding="utf-8")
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
                self.assertNotIn(forbidden_js, js_src, f"{forbidden_js} found in docs/{js_name}")


if __name__ == "__main__":
    unittest.main()

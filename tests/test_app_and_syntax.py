"""Compilation, CLI, security-invariant, and optional Qt smoke tests."""

from __future__ import annotations

import ast
import importlib.util
import subprocess
import sys
import unittest
from pathlib import Path

from nibble_search import APP_NAME, __version__

REPO_ROOT = Path(__file__).resolve().parent.parent
PKG_DIR = REPO_ROOT / "nibble_search"


class TestPackageIntegrity(unittest.TestCase):
    def test_all_python_modules_parse_cleanly(self) -> None:
        py_files = sorted(PKG_DIR.glob("*.py")) + [REPO_ROOT / "main.py"]
        self.assertGreaterEqual(len(py_files), 10)
        for path in py_files:
            source = path.read_text(encoding="utf-8")
            ast.parse(source, filename=str(path))

    def test_no_bypass_or_hardcoded_secret_patterns(self) -> None:
        forbidden = (
            "byte8b_dev",
            "QTWEBENGINE_DISABLE_SANDBOX",
            "ignoreSslErrors",
            "setApplicationProxy",
            "x-frame-options",
            "subprocess",
            "eval(",
            "exec(",
        )
        for path in sorted(PKG_DIR.glob("*.py")):
            text = path.read_text(encoding="utf-8")
            # Ignore QDialog.exec() / QApplication.exec() method calls
            cleaned = text.replace(".exec()", "")
            lowered = cleaned.lower()
            for token in forbidden:
                self.assertNotIn(
                    token.lower(),
                    lowered,
                    f"Unexpected pattern {token!r} found in {path.name}",
                )

    def test_cli_version_flag(self) -> None:
        proc = subprocess.run(
            [sys.executable, "-m", "nibble_search", "--version"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn(f"{APP_NAME} {__version__}", proc.stdout)

    def test_missing_pyside6_prints_friendly_install_hint(self) -> None:
        if importlib.util.find_spec("PySide6") is not None:
            self.skipTest("PySide6 is installed in this environment")
        proc = subprocess.run(
            [sys.executable, "main.py"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 1)
        self.assertIn("pip install -r requirements.txt", proc.stderr)

    def test_cli_parses_verbose_js_flag(self) -> None:
        from nibble_search.app import _parse_args

        self.assertFalse(_parse_args([]).verbose_js)
        self.assertTrue(_parse_args(["--verbose-js"]).verbose_js)

    def test_safesearch_interceptor_redirect_loop_guard(self) -> None:
        if importlib.util.find_spec("PySide6") is None:
            self.skipTest("PySide6 is not installed in this environment")
        from nibble_search.browser_engine import SafeRequestInterceptor
        from nibble_search.models import default_global_policy

        interceptor = SafeRequestInterceptor(default_global_policy)
        self.assertTrue(interceptor._allow_redirect("https://www.google.com/search?q=python&sei=1"))
        self.assertTrue(interceptor._allow_redirect("https://www.google.com/search?q=python&sei=2"))
        self.assertFalse(interceptor._allow_redirect("https://www.google.com/search?q=python&sei=3"))
        self.assertTrue(interceptor._allow_redirect("https://www.google.com/search?q=html&sei=4"))


if __name__ == "__main__":
    unittest.main()

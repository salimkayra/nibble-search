"""Validation tests for the static GitHub Pages site, Web Edition, and Nibble Bot."""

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
            "chat.html",
            "chat.css",
            "chat.js",
        ):
            self.assertTrue((DOCS_DIR / name).is_file(), f"Missing docs/{name}")

    def test_html_and_css_pass_static_checks(self) -> None:
        for name in (
            "index.html",
            "styles.css",
            "app.js",
            "app.html",
            "webapp.css",
            "chat.html",
            "chat.css",
        ):
            src = (DOCS_DIR / name).read_text(encoding="utf-8")
            self.assertEqual(check_code(src, name), [], f"Diagnostics in docs/{name}")

    def test_js_files_pass_node_syntax_check(self) -> None:
        node = shutil.which("node")
        if node is None:
            self.skipTest("node is not installed")
        for name in ("app.js", "webapp.js", "chat.js"):
            proc = subprocess.run(
                [node, "--check", str(DOCS_DIR / name)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"docs/{name}: {proc.stderr}")

    def test_chatbot_behavioral_flows_in_node(self) -> None:
        node = shutil.which("node")
        if node is None:
            self.skipTest("node is not installed")
        script = (
            'const fs = require("fs");'
            'const vm = require("vm");'
            f'const src = fs.readFileSync({str(DOCS_DIR / "chat.js")!r}, "utf8");'
            "const ctx = {"
            "  window: { localStorage: { getItem: () => null, setItem: () => {} }, setTimeout: () => 1, clearTimeout: () => {} },"
            "  document: { addEventListener: () => {} },"
            "  navigator: {},"
            "  Set, Array, Object, RegExp, Math, Date, JSON, String, Boolean, Error, decodeURIComponent,"
            "};"
            "vm.createContext(ctx);"
            "vm.runInContext(src, ctx);"
            "const chat = ctx.newChatObject();"
            'const g = ctx.generateReply("hello", chat);'
            'if (!g.text.includes("Nibble Bot")) throw new Error("greeting");'
            'const q = ctx.generateReply("center a div with flexbox", chat);'
            'if (!q.code.includes("display: flex")) throw new Error("flexbox");'
            'const tip = ctx.generateReply("Tell me more", chat);'
            'if (!tip.text.includes("place-items")) throw new Error("tip");'
            'const chk = ctx.generateReply("/check ```python\\nif x = 5\\n    print \\"hi\\"\\n```", chat);'
            'if (!chk.text.includes("colon")) throw new Error("check");'
            'ctx.generateReply("/quiz python", chat);'
            'if (!chat.activeQuiz) throw new Error("quiz start");'
            'const res = ctx.generateReply(chat.activeQuiz.answer, chat);'
            'if (!res.text.includes("Correct") || chat.quizRight !== 1) throw new Error("quiz score");'
            'const blk = ctx.generateReply("explain badword", chat);'
            'if (!blk.blocked) throw new Error("keyword filter");'
        )
        proc = subprocess.run([node, "-e", script], capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_site_has_no_iframes_download_wrappers_external_cdns_or_unsafe_js(self) -> None:
        for html_name in ("index.html", "app.html", "chat.html"):
            html_src = (DOCS_DIR / html_name).read_text(encoding="utf-8").lower()
            self.assertNotIn("<iframe", html_src, html_name)
            self.assertIsNone(re.search(r"<a\b[^>]*\bdownload\b", html_src), html_name)
            self.assertIsNone(re.search(r"<(?:script|link)\b[^>]*https?://", html_src), html_name)
            self.assertNotIn("byte8b_dev", html_src, html_name)

        unsafe_patterns = (
            r"\.innerHTML\s*=",
            r"\.outerHTML\s*=",
            r"\bdocument\.write\s*\(",
            r"\beval\s*\(",
            r"\bnew\s+Function\b",
            r"\bcreateObjectURL\b",
            r"\bnew\s+Blob\b",
            r"\bfetch\s*\(",
            r"\bXMLHttpRequest\b",
            r"byte8b_dev",
        )
        for js_name in ("app.js", "webapp.js", "chat.js"):
            js_src = (DOCS_DIR / js_name).read_text(encoding="utf-8")
            for pattern in unsafe_patterns:
                self.assertIsNone(
                    re.search(pattern, js_src),
                    f"Pattern {pattern!r} matched in docs/{js_name}",
                )


if __name__ == "__main__":
    unittest.main()

"""Tests for nibble_search.coding_agent."""

from __future__ import annotations

import unittest

from nibble_search.coding_agent import OfflineCodingAgent, check_code, explain_code, format_code
from nibble_search.models import default_global_policy


class TestStaticAnalyzers(unittest.TestCase):
    def test_python_checker_valid_and_missing_colon(self) -> None:
        self.assertEqual(check_code("def add(a, b):\n    return a + b\n", "math.py"), [])

        diags = check_code("if x > 5\n    print(x)\n", "bad.py")
        self.assertEqual(len(diags), 1)
        self.assertEqual(diags[0].level, "error")
        self.assertEqual(diags[0].line, 1)
        self.assertIn("colon", diags[0].message.lower())

    def test_python_checker_warnings(self) -> None:
        code = "def f(items=[]):\n    try:\n        return items\n    except:\n        return []\n"
        diags = check_code(code, "warn.py")
        levels = [d.level for d in diags]
        self.assertIn("warning", levels)
        self.assertEqual(len(diags), 2)

    def test_html_checker_detects_unclosed_and_missing_alt(self) -> None:
        valid = "<!DOCTYPE html><html><head><title>Hi</title></head><body><br><img src='a.png' alt='A'></body></html>"
        self.assertEqual(check_code(valid, "index.html"), [])

        broken = "<html><body><div><p>Hello</div><img src='a.png'></body></html>"
        diags = check_code(broken, "broken.html")
        messages = " ".join(d.message for d in diags)
        self.assertIn("<p>", messages)
        self.assertIn("alt", messages)
        self.assertIn("DOCTYPE", messages)

    def test_css_and_js_brace_checking(self) -> None:
        self.assertEqual(check_code("body { color: #fff; /* ok */ }\n", "style.css"), [])
        css_diags = check_code("body { color: #fff;\n", "style.css")
        self.assertTrue(any(d.level == "error" for d in css_diags))

        js_diags = check_code("var x = 1;\nif (x == 1) { console.log('{ok}'); }\n", "app.js")
        self.assertTrue(all(d.level == "info" for d in js_diags))
        self.assertEqual(len(js_diags), 2)

        js_err = check_code("function f() {\n  return (1 + 2;\n}\n", "bad.js")
        self.assertTrue(any(d.level == "error" for d in js_err))

    def test_json_checker_and_formatter(self) -> None:
        self.assertEqual(check_code('{"a": 1}', "data.json"), [])
        self.assertEqual(len(check_code('{"a": }', "data.json")), 1)

        msg, edit = format_code('{"a":1,"b":[2,3]}', "data.json")
        self.assertIsNotNone(edit)
        assert edit is not None
        self.assertIn('"a": 1', edit.content)
        self.assertIn("Review & Save", msg)

    def test_explain_code_python_and_html(self) -> None:
        py_summary = explain_code("import math\ndef area(r):\n    return math.pi * r * r\n", "circle.py")
        self.assertIn("math", py_summary)
        self.assertIn("area(r)", py_summary)

        html_summary = explain_code(
            "<!DOCTYPE html><html><head><title>Demo</title></head><body><h1>Welcome</h1></body></html>",
            "demo.html",
        )
        self.assertIn("Demo", html_summary)
        self.assertIn("Welcome", html_summary)


class TestOfflineCodingAgent(unittest.TestCase):
    def setUp(self) -> None:
        self.agent = OfflineCodingAgent()
        self.policy = default_global_policy()

    def test_answers_language_specific_questions(self) -> None:
        py_res = self.agent.respond("How do I write a for loop in Python?", policy=self.policy)
        self.assertIn("Python Loops", py_res.reply)
        self.assertIn("range", py_res.code_snippet)

        css_res = self.agent.respond("How do I center a div with flexbox in css?", policy=self.policy)
        self.assertIn("Flexbox", css_res.reply)
        self.assertIn("display: flex", css_res.code_snippet)

        js_res = self.agent.respond("How do JavaScript loops work?", policy=self.policy)
        self.assertIn("JavaScript Loops", js_res.reply)

    def test_respects_blocked_keywords_even_in_allowlist_mode(self) -> None:
        self.policy.allowlist_only = True
        # Safe question still works in allowlist-only browsing mode
        ok = self.agent.respond("Explain Python functions", policy=self.policy)
        self.assertFalse(ok.blocked_by_filter)
        self.assertIn("def ", ok.code_snippet)

        # Blocked keyword is stopped
        blocked = self.agent.respond("how to print badword in python", policy=self.policy)
        self.assertTrue(blocked.blocked_by_filter)

    def test_new_template_returns_proposed_edit(self) -> None:
        res = self.agent.respond("/new html", policy=self.policy)
        self.assertIsNotNone(res.proposed_edit)
        assert res.proposed_edit is not None
        self.assertEqual(res.proposed_edit.rel_path, "index.html")
        self.assertIn("<!DOCTYPE html>", res.proposed_edit.content)

    def test_check_and_explain_commands_use_active_file(self) -> None:
        res = self.agent.respond(
            "/check",
            policy=self.policy,
            active_file="app.py",
            active_code="for i in range(5)\n    print(i)\n",
        )
        self.assertEqual(len(res.diagnostics), 1)
        self.assertIn("Line 1", res.reply)


if __name__ == "__main__":
    unittest.main()

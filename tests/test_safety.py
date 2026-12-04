"""Tests for nibble_search.safety."""

from __future__ import annotations

import unittest

from nibble_search.models import default_global_policy
from nibble_search.safety import (
    build_navigation_target,
    clean_domain_rule,
    enforce_safesearch_url,
    evaluate_safety,
    evaluate_subresource_url,
    is_domain_match,
    looks_like_url,
    normalize_url,
)


class TestSafetyHelpers(unittest.TestCase):
    def test_looks_like_url(self) -> None:
        self.assertTrue(looks_like_url("w3schools.com"))
        self.assertTrue(looks_like_url("https://www.w3schools.com/html/tryit.asp"))
        self.assertTrue(looks_like_url("http://example.org:8080/test"))
        self.assertTrue(looks_like_url("javascript:alert(1)"))
        self.assertTrue(looks_like_url("file:///etc/passwd"))
        self.assertFalse(looks_like_url("python list tutorial"))
        self.assertFalse(looks_like_url("w3schools"))
        self.assertFalse(looks_like_url("python: list comprehension"))
        self.assertFalse(looks_like_url("   "))

    def test_clean_domain_and_matching(self) -> None:
        self.assertEqual(clean_domain_rule("https://WWW.W3Schools.com/html/"), "w3schools.com")
        self.assertEqual(clean_domain_rule("example.com:8443/path"), "example.com")
        self.assertTrue(is_domain_match("www.w3schools.com", "w3schools.com"))
        self.assertTrue(is_domain_match("tryit.w3schools.com", "www.w3schools.com"))
        self.assertFalse(is_domain_match("notw3schools.com", "w3schools.com"))

    def test_normalize_url(self) -> None:
        self.assertEqual(normalize_url("w3schools.com"), "https://w3schools.com")
        self.assertEqual(normalize_url("http://example.com"), "http://example.com")


class TestSafetyEvaluation(unittest.TestCase):
    def setUp(self) -> None:
        self.policy = default_global_policy()

    def test_allows_w3schools_and_subdomains(self) -> None:
        for url in (
            "https://www.w3schools.com/",
            "https://www.w3schools.com/python/default.asp",
            "https://www.w3schools.com/html/tryit.asp?filename=tryhtml_default",
            "https://spaces.w3schools.com/",
        ):
            res = evaluate_safety(url, self.policy)
            self.assertFalse(res.blocked, f"Expected {url} to be allowed: {res}")

    def test_blocks_dangerous_schemes_even_when_shield_paused(self) -> None:
        self.policy.master_shield = False
        for dangerous in ("file:///etc/passwd", "javascript:alert(1)", "ftp://example.com/a"):
            res = evaluate_safety(dangerous, self.policy)
            self.assertTrue(res.blocked, f"Expected {dangerous} to be blocked")
            self.assertIn("Scheme:", res.matched_rule)

    def test_allows_about_blank_and_srcdoc(self) -> None:
        self.assertFalse(evaluate_safety("about:blank", self.policy).blocked)
        self.assertFalse(evaluate_safety("about:srcdoc", self.policy).blocked)

    def test_blocks_domains_and_subdomains_without_false_positives(self) -> None:
        self.assertTrue(evaluate_safety("https://bad-example.com/page", self.policy).blocked)
        self.assertTrue(evaluate_safety("https://sub.bad-example.com/", self.policy).blocked)
        self.assertTrue(evaluate_safety("visit bad-example.com now", self.policy).blocked)
        self.assertFalse(evaluate_safety("https://notbad-example.com/", self.policy).blocked)

    def test_blocks_keywords_with_word_boundaries_and_url_decoding(self) -> None:
        self.assertTrue(evaluate_safety("this has a badword here", self.policy).blocked)
        self.assertTrue(evaluate_safety("https://www.google.com/search?q=badword", self.policy).blocked)
        self.assertTrue(
            evaluate_safety("https://www.google.com/search?q=%62%61%64%77%6f%72%64", self.policy).blocked
        )
        # 'curse' should NOT block 'recursive' or 'recursion'
        self.assertFalse(evaluate_safety("python recursive function", self.policy).blocked)
        self.assertFalse(evaluate_safety("https://www.w3schools.com/python/gloss_python_function_recursion.asp", self.policy).blocked)

    def test_strict_allowlist_mode(self) -> None:
        self.policy.allowlist_only = True
        self.assertFalse(evaluate_safety("https://www.w3schools.com/css/", self.policy).blocked)
        self.assertFalse(evaluate_safety("https://campus.w3schools.com/", self.policy).blocked)
        self.assertFalse(evaluate_safety("https://scratch.mit.edu/projects/editor/", self.policy).blocked)

        blocked_search = evaluate_safety("learn html", self.policy)
        self.assertTrue(blocked_search.blocked)
        self.assertIn("Allowlist-Only", blocked_search.matched_rule)

        blocked_site = evaluate_safety("https://example.org/", self.policy)
        self.assertTrue(blocked_site.blocked)
        self.assertIn("Unapproved Domain", blocked_site.matched_rule)

    def test_master_shield_off_allows_regular_web_content(self) -> None:
        self.policy.master_shield = False
        self.assertFalse(evaluate_safety("https://bad-example.com/", self.policy).blocked)
        self.assertFalse(evaluate_safety("badword query", self.policy).blocked)

    def test_subresource_filter_blocks_bad_domains_only(self) -> None:
        self.policy.allowlist_only = True
        self.assertFalse(evaluate_subresource_url("https://fonts.googleapis.com/css2", self.policy).blocked)
        self.assertFalse(evaluate_subresource_url("about:blank", self.policy).blocked)
        self.assertFalse(evaluate_subresource_url("data:image/png;base64,AAA", self.policy).blocked)
        self.assertFalse(evaluate_subresource_url("blob:https://www.w3schools.com/123", self.policy).blocked)
        self.assertTrue(evaluate_subresource_url("https://cdn.malware-test.net/a.js", self.policy).blocked)
        self.assertTrue(evaluate_subresource_url("file:///etc/passwd", self.policy).blocked)


class TestSafeSearch(unittest.TestCase):
    def setUp(self) -> None:
        self.policy = default_global_policy()

    def test_build_navigation_target_for_search_has_no_iframe_hack(self) -> None:
        url = build_navigation_target("python loops", self.policy)
        self.assertEqual(url, "https://www.google.com/search?q=python+loops&safe=active")
        self.assertNotIn("igu=1", url)

    def test_enforce_safesearch_google_duckduckgo_bing(self) -> None:
        g = enforce_safesearch_url("https://www.google.com/search?q=html&safe=off", self.policy)
        self.assertIsNotNone(g)
        assert g is not None
        self.assertIn("safe=active", g)
        # Already compliant -> None (no redirect loop)
        self.assertIsNone(enforce_safesearch_url(g, self.policy))

        ddg = enforce_safesearch_url("https://duckduckgo.com/?q=css", self.policy)
        self.assertIsNotNone(ddg)
        assert ddg is not None
        self.assertIn("kp=1", ddg)
        self.assertIsNone(enforce_safesearch_url(ddg, self.policy))

        bing = enforce_safesearch_url("https://www.bing.com/search?q=js&adlt=off", self.policy)
        self.assertIsNotNone(bing)
        assert bing is not None
        self.assertIn("adlt=strict", bing)
        self.assertIsNone(enforce_safesearch_url(bing, self.policy))

    def test_enforce_safesearch_disabled(self) -> None:
        self.policy.safe_search = False
        self.assertIsNone(enforce_safesearch_url("https://www.google.com/search?q=html", self.policy))
        self.assertEqual(
            build_navigation_target("python loops", self.policy),
            "https://www.google.com/search?q=python+loops",
        )


if __name__ == "__main__":
    unittest.main()

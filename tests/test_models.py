"""Tests for nibble_search.models."""

from __future__ import annotations

import unittest

from nibble_search.models import (
    ROLE_ADMIN,
    ROLE_USER,
    Account,
    Bookmark,
    SafetyPolicy,
    default_global_policy,
)


class TestModels(unittest.TestCase):
    def test_default_policy_includes_w3schools_and_learning_sites(self) -> None:
        policy = default_global_policy()
        titles = {bm.title for bm in policy.safe_bookmarks}
        self.assertIn("W3Schools", titles)
        self.assertIn("Wikipedia", titles)
        self.assertIn("MDN Web Docs", titles)
        self.assertIn("Python.org", titles)
        self.assertIn("Scratch", titles)
        self.assertIn("Khan Academy", titles)
        w3 = next(bm for bm in policy.safe_bookmarks if bm.title == "W3Schools")
        self.assertEqual(w3.url, "https://www.w3schools.com/")
        self.assertFalse(hasattr(w3, "blocksIframe"))

    def test_policy_clone_is_deep_copy(self) -> None:
        original = default_global_policy()
        cloned = original.clone()
        cloned.blocked_domains.append("extra.example")
        cloned.blocked_keywords.append("secret")
        cloned.safe_bookmarks[0].title = "Mutated"

        self.assertNotIn("extra.example", original.blocked_domains)
        self.assertNotIn("secret", original.blocked_keywords)
        self.assertNotEqual(original.safe_bookmarks[0].title, "Mutated")

    def test_policy_serialization_round_trip(self) -> None:
        policy = default_global_policy()
        policy.allowlist_only = True
        policy.safe_bookmarks.append(
            Bookmark(title="Code.org", desc="Learn CS", url="https://code.org/", badge="C")
        )
        restored = SafetyPolicy.from_dict(policy.to_dict())
        self.assertEqual(restored.to_dict(), policy.to_dict())
        self.assertEqual(restored.active_rule_count(), policy.active_rule_count())

    def test_account_invalid_role_falls_back_to_user(self) -> None:
        acc = Account.from_dict(
            {"username": "kid1", "password_hash": "pbkdf2_sha256$1$aa$bb", "role": "superuser"}
        )
        self.assertEqual(acc.role, ROLE_USER)
        self.assertFalse(acc.is_admin)

        admin = Account.from_dict(
            {"username": "parent", "password_hash": "pbkdf2_sha256$1$aa$bb", "role": ROLE_ADMIN}
        )
        self.assertTrue(admin.is_admin)


if __name__ == "__main__":
    unittest.main()

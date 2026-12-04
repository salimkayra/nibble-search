"""Tests for nibble_search.storage."""

from __future__ import annotations

import os
import stat
import tempfile
import unittest
from pathlib import Path

from nibble_search.models import ROLE_ADMIN, ROLE_USER, SCOPE_ALL, SCOPE_GUEST
from nibble_search.storage import AppStore, hash_password, verify_password


class TestPasswordHashing(unittest.TestCase):
    def test_salted_pbkdf2_hash_and_verify(self) -> None:
        h1 = hash_password("correct-horse", iterations=10_000)
        h2 = hash_password("correct-horse", iterations=10_000)
        self.assertNotEqual(h1, h2)
        self.assertNotIn("correct-horse", h1)
        self.assertTrue(verify_password("correct-horse", h1))
        self.assertTrue(verify_password("correct-horse", h2))
        self.assertFalse(verify_password("wrong-password", h1))
        self.assertFalse(verify_password("anything", "malformed-hash"))


class TestAppStore(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.state_file = Path(self._tmp.name) / "state.json"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_first_run_has_no_admin_and_no_hardcoded_password(self) -> None:
        store = AppStore(self.state_file)
        self.assertFalse(store.has_admin())
        self.assertEqual(store.list_accounts(), [])
        self.assertIsNone(store.current_user)

    def test_admin_setup_user_registration_and_persistence(self) -> None:
        store = AppStore(self.state_file)
        admin = store.create_admin("parent_admin", "StrongPass123")
        self.assertEqual(admin.role, ROLE_ADMIN)
        self.assertTrue(store.is_admin_signed_in())

        # Cannot create a second initial admin
        with self.assertRaises(ValueError):
            store.create_admin("other_admin", "AnotherPass123")

        # File permissions on POSIX should be owner-only (0o600)
        if os.name == "posix":
            mode = stat.S_IMODE(self.state_file.stat().st_mode)
            self.assertEqual(mode, 0o600)

        # Plaintext password must not appear on disk
        raw = self.state_file.read_text(encoding="utf-8")
        self.assertNotIn("StrongPass123", raw)

        kid = store.register_user("student_coder", "kidpass")
        self.assertEqual(kid.role, ROLE_USER)
        self.assertFalse(store.is_admin_signed_in())

        # Duplicate username rejected case-insensitively
        with self.assertRaises(ValueError):
            store.register_user("STUDENT_CODER", "otherpass")

        # Reload in fresh store
        reloaded = AppStore(self.state_file)
        self.assertTrue(reloaded.has_admin())
        self.assertIsNone(reloaded.authenticate("parent_admin", "wrong"))
        logged_in = reloaded.authenticate("PARENT_ADMIN", "StrongPass123")
        self.assertIsNotNone(logged_in)
        assert logged_in is not None
        self.assertTrue(logged_in.is_admin)

        reloaded.change_password("parent_admin", "StrongPass123", "NewStrongPass!")
        self.assertIsNone(reloaded.authenticate("parent_admin", "StrongPass123"))
        self.assertIsNotNone(reloaded.authenticate("parent_admin", "NewStrongPass!"))

    def test_reserved_and_invalid_usernames_rejected(self) -> None:
        store = AppStore(self.state_file)
        for bad in ("ab", "__ALL__", "__GUEST__", "bad name", "-leading"):
            with self.assertRaises(ValueError):
                store.register_user(bad, "password123")

    def test_per_account_policy_overrides_and_reset(self) -> None:
        store = AppStore(self.state_file)
        store.create_admin("teacher", "TeacherPass1")
        store.register_user("alex", "alex1234", sign_in=False)

        # Global edit affects everyone without override
        self.assertTrue(store.add_blocked_domain(SCOPE_ALL, "https://distracting.example/home"))
        self.assertIn("distracting.example", store.get_effective_policy("alex").blocked_domains)
        self.assertIn("distracting.example", store.get_effective_policy(SCOPE_GUEST).blocked_domains)

        # Override for Alex does not mutate global policy
        store.set_policy_flag("alex", "allowlist_only", True)
        self.assertTrue(store.has_custom_policy("alex"))
        self.assertTrue(store.get_effective_policy("alex").allowlist_only)
        self.assertFalse(store.get_policy_for_scope(SCOPE_ALL).allowlist_only)

        # Invalid bookmark rejected; valid bookmark persisted
        self.assertFalse(store.add_bookmark("alex", "Broken", "not a url"))
        self.assertTrue(store.add_bookmark("alex", "Code.org", "code.org"))

        # Reload verifies persistence
        reloaded = AppStore(self.state_file)
        self.assertTrue(reloaded.has_custom_policy("alex"))
        self.assertTrue(reloaded.get_effective_policy("alex").allowlist_only)
        self.assertTrue(
            any(b.title == "Code.org" for b in reloaded.get_effective_policy("alex").safe_bookmarks)
        )

        # Reset returns Alex to global defaults
        reloaded.reset_account_policy("alex")
        self.assertFalse(reloaded.has_custom_policy("alex"))
        self.assertFalse(reloaded.get_effective_policy("alex").allowlist_only)

    def test_corrupt_state_file_is_backed_up_and_recovered(self) -> None:
        self.state_file.write_text("{not valid json", encoding="utf-8")
        store = AppStore(self.state_file)
        self.assertTrue(store.recovered_from_corrupt)
        self.assertTrue(Path(str(self.state_file) + ".corrupt").exists())
        self.assertFalse(store.has_admin())
        self.assertGreater(len(store.get_effective_policy().safe_bookmarks), 0)


if __name__ == "__main__":
    unittest.main()

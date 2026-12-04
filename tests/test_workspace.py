"""Tests for nibble_search.workspace."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from nibble_search.workspace import MAX_FILE_BYTES, ProjectWorkspace, WorkspaceError


class TestProjectWorkspace(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name) / "project"
        self.root.mkdir()
        self.outside = Path(self._tmp.name) / "outside.txt"
        self.outside.write_text("secret outside content", encoding="utf-8")
        self.ws = ProjectWorkspace(self.root)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_requires_confirmation_to_write(self) -> None:
        with self.assertRaises(PermissionError):
            self.ws.write_file("index.html", "<h1>Hi</h1>")
        self.assertFalse((self.root / "index.html").exists())

        written = self.ws.write_file("index.html", "<h1>Hi</h1>\n", confirmed=True)
        self.assertTrue(written.exists())
        self.assertEqual(self.ws.read_file("index.html"), "<h1>Hi</h1>\n")

    def test_preview_diff_for_new_and_updated_files(self) -> None:
        new_diff = self.ws.preview_diff("main.py", "print('hello')\n")
        self.assertIn("/dev/null (new file)", new_diff)
        self.assertIn("+print('hello')", new_diff)

        self.ws.write_file("main.py", "print('hello')\n", confirmed=True)
        self.assertEqual(self.ws.preview_diff("main.py", "print('hello')\n"), "")

        edit_diff = self.ws.preview_diff("main.py", "print('world')\n")
        self.assertIn("-print('hello')", edit_diff)
        self.assertIn("+print('world')", edit_diff)

    def test_blocks_path_traversal_absolute_dotfiles_and_disallowed_exts(self) -> None:
        bad_paths = [
            "../outside.txt",
            "sub/../../outside.txt",
            str(self.outside),
            "/etc/passwd",
            "C:evil.py",
            ".env",
            ".git/config",
            "__pycache__/foo.py",
            "malware.exe",
            "script.sh",
            "no_extension",
            "bad\x00.py",
        ]
        for bad in bad_paths:
            with self.assertRaises(WorkspaceError, msg=f"Should reject {bad!r}"):
                self.ws.resolve_safe_path(bad)

    def test_blocks_symlinks_escaping_workspace(self) -> None:
        if not hasattr(os, "symlink"):
            self.skipTest("Symlinks unsupported on this platform")
        link = self.root / "escape.txt"
        link.symlink_to(self.outside)
        self.assertNotIn("escape.txt", self.ws.list_files())
        with self.assertRaises(WorkspaceError):
            self.ws.read_file("escape.txt")
        with self.assertRaises(WorkspaceError):
            self.ws.write_file("escape.txt", "overwrite", confirmed=True)

    def test_list_files_excludes_ignored_dirs_and_binary_exts(self) -> None:
        self.ws.write_file("src/app.py", "x = 1\n", confirmed=True)
        self.ws.write_file("index.html", "<p>ok</p>\n", confirmed=True)
        (self.root / "photo.png").write_bytes(b"\x89PNG")
        (self.root / ".hidden.py").write_text("x = 2\n", encoding="utf-8")
        git_dir = self.root / ".git"
        git_dir.mkdir()
        (git_dir / "note.txt").write_text("internal", encoding="utf-8")

        self.assertEqual(self.ws.list_files(), ["index.html", "src/app.py"])

    def test_rejects_oversized_files(self) -> None:
        big = "a" * (MAX_FILE_BYTES + 10)
        with self.assertRaises(WorkspaceError):
            self.ws.write_file("huge.txt", big, confirmed=True)


if __name__ == "__main__":
    unittest.main()

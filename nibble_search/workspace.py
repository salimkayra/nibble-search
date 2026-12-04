"""Confined local project folder manager with diff previews and save confirmation."""

from __future__ import annotations

import difflib
import os
import tempfile
from pathlib import Path
from typing import FrozenSet, List

ALLOWED_EXTENSIONS: FrozenSet[str] = frozenset(
    {
        ".html",
        ".htm",
        ".css",
        ".js",
        ".mjs",
        ".py",
        ".json",
        ".md",
        ".txt",
        ".svg",
        ".xml",
        ".csv",
    }
)

IGNORED_DIRS: FrozenSet[str] = frozenset(
    {
        ".git",
        ".venv",
        "venv",
        "env",
        "__pycache__",
        "node_modules",
        ".mypy_cache",
        ".pytest_cache",
        ".idea",
        ".vscode",
        "dist",
        "build",
    }
)

MAX_FILE_BYTES = 512 * 1024  # 512 KiB
MAX_LISTED_FILES = 500


class WorkspaceError(ValueError):
    """Raised when a requested workspace operation violates confinement or safety rules."""


class ProjectWorkspace:
    """Provides safe, path-confined text file access inside a single chosen folder."""

    def __init__(self, root: Path) -> None:
        resolved = Path(root).expanduser().resolve()
        if not resolved.exists() or not resolved.is_dir():
            raise WorkspaceError(f"Project folder does not exist: {root}")
        self.root: Path = resolved

    def _is_within_root(self, candidate: Path) -> bool:
        try:
            candidate.relative_to(self.root)
            return True
        except ValueError:
            return False

    def validate_extension(self, path: Path) -> None:
        ext = path.suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
            raise WorkspaceError(
                f'Unsupported file type "{ext or "(none)"}". Allowed types: {allowed}'
            )

    def resolve_safe_path(self, rel_path: str, must_exist: bool = False) -> Path:
        """Resolve a relative path strictly inside self.root without escaping via symlinks."""
        cleaned = rel_path.strip().replace("\\", "/")
        if not cleaned or "\x00" in cleaned:
            raise WorkspaceError("File path cannot be empty or contain NUL bytes.")
        if cleaned.startswith("/") or os.path.isabs(cleaned) or ":" in cleaned.split("/", 1)[0]:
            raise WorkspaceError("Only relative paths inside the project folder are allowed.")

        rel = Path(cleaned)
        if any(part in ("", ".", "..") for part in rel.parts):
            raise WorkspaceError('Path cannot contain "..", ".", or empty segments.')
        if any(part.startswith(".") for part in rel.parts):
            raise WorkspaceError("Hidden files and dotfiles cannot be edited here.")
        if any(part in IGNORED_DIRS for part in rel.parts[:-1]):
            raise WorkspaceError("Cannot access files inside ignored system/build folders.")

        self.validate_extension(rel)

        candidate = self.root.joinpath(rel)

        # Reject symlinks anywhere along existing path segments
        current = self.root
        for part in rel.parts:
            current = current / part
            if current.is_symlink():
                raise WorkspaceError("Symlinks are not allowed inside the project editor.")

        resolved = candidate.resolve()
        if not self._is_within_root(resolved):
            raise WorkspaceError("Requested path escapes the chosen project folder.")

        if must_exist:
            if not resolved.exists() or not resolved.is_file():
                raise WorkspaceError(f"File not found: {cleaned}")
        elif resolved.exists() and resolved.is_dir():
            raise WorkspaceError(f"Path points to a folder, not a file: {cleaned}")

        return resolved

    def list_files(self) -> List[str]:
        """Return sorted relative POSIX paths for supported code/text files in the folder."""
        results: List[str] = []
        for dirpath, dirnames, filenames in os.walk(self.root, topdown=True, followlinks=False):
            # Prune hidden, ignored, and symlinked subdirectories
            dirnames[:] = sorted(
                d
                for d in dirnames
                if not d.startswith(".")
                and d not in IGNORED_DIRS
                and not (Path(dirpath) / d).is_symlink()
            )
            for fname in sorted(filenames):
                if fname.startswith("."):
                    continue
                fpath = Path(dirpath) / fname
                if fpath.is_symlink():
                    continue
                if fpath.suffix.lower() not in ALLOWED_EXTENSIONS:
                    continue
                try:
                    if fpath.stat().st_size > MAX_FILE_BYTES:
                        continue
                except OSError:
                    continue
                rel = fpath.relative_to(self.root).as_posix()
                results.append(rel)
                if len(results) >= MAX_LISTED_FILES:
                    return results
        return results

    def read_file(self, rel_path: str) -> str:
        """Read a UTF-8 text file from the project folder within the size limit."""
        target = self.resolve_safe_path(rel_path, must_exist=True)
        size = target.stat().st_size
        if size > MAX_FILE_BYTES:
            raise WorkspaceError(
                f"File is too large ({size} bytes; limit is {MAX_FILE_BYTES} bytes)."
            )
        try:
            return target.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise WorkspaceError("File is not valid UTF-8 text.") from exc

    def file_exists(self, rel_path: str) -> bool:
        try:
            target = self.resolve_safe_path(rel_path, must_exist=False)
        except WorkspaceError:
            return False
        return target.is_file()

    def preview_diff(self, rel_path: str, new_content: str) -> str:
        """Generate a unified diff between the current file (or empty new file) and new_content."""
        target = self.resolve_safe_path(rel_path, must_exist=False)
        norm_rel = target.relative_to(self.root).as_posix()
        encoded = new_content.encode("utf-8")
        if len(encoded) > MAX_FILE_BYTES:
            raise WorkspaceError(
                f"Content exceeds maximum allowed file size ({MAX_FILE_BYTES} bytes)."
            )

        if target.exists():
            old_content = self.read_file(norm_rel)
            from_label = f"a/{norm_rel}"
        else:
            old_content = ""
            from_label = "/dev/null (new file)"

        if old_content == new_content and target.exists():
            return ""

        diff_lines = list(
            difflib.unified_diff(
                old_content.splitlines(keepends=True),
                new_content.splitlines(keepends=True),
                fromfile=from_label,
                tofile=f"b/{norm_rel}",
                n=3,
            )
        )
        return "".join(diff_lines)

    def write_file(self, rel_path: str, new_content: str, *, confirmed: bool = False) -> Path:
        """Atomically write new_content to rel_path ONLY when confirmed=True."""
        if confirmed is not True:
            raise PermissionError("Saving a project file requires explicit user confirmation.")

        encoded = new_content.encode("utf-8")
        if len(encoded) > MAX_FILE_BYTES:
            raise WorkspaceError(
                f"Content exceeds maximum allowed file size ({MAX_FILE_BYTES} bytes)."
            )

        target = self.resolve_safe_path(rel_path, must_exist=False)
        target.parent.mkdir(parents=True, exist_ok=True)

        # Re-verify parent resolution after mkdir
        if not self._is_within_root(target.parent.resolve()):
            raise WorkspaceError("Target directory escapes the chosen project folder.")

        fd, tmp_name = tempfile.mkstemp(
            prefix=f".{target.name}.", suffix=".tmp", dir=str(target.parent)
        )
        tmp_path = Path(tmp_name)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(encoded)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_path, target)
        except Exception:
            try:
                tmp_path.unlink()
            except OSError:
                pass
            raise

        return target

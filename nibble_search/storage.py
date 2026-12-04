"""Persistent storage and salted PBKDF2 authentication for Nibble Search."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import sys
import tempfile
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

from nibble_search.models import (
    ROLE_ADMIN,
    ROLE_USER,
    SCOPE_ALL,
    SCOPE_GUEST,
    Account,
    Bookmark,
    SafetyPolicy,
    UserSession,
    default_global_policy,
)
from nibble_search.safety import clean_domain_rule, extract_hostname, looks_like_url, normalize_url

PBKDF2_ALGORITHM = "pbkdf2_sha256"
PBKDF2_ITERATIONS = 260_000
SCHEMA_VERSION = 1

_USERNAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{2,31}$")
_RESERVED_KEYS = frozenset({SCOPE_ALL.lower(), SCOPE_GUEST.lower()})
_VALID_POLICY_FLAGS = frozenset(
    {"master_shield", "safe_search", "domain_filter", "keyword_filter", "allowlist_only"}
)


def default_state_path() -> Path:
    """Return the platform-appropriate path for persisting accounts and policies."""
    override = os.environ.get("NIBBLE_SEARCH_STATE", "").strip()
    if override:
        return Path(override).expanduser()

    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA")
        base = Path(appdata) if appdata else Path.home() / "AppData" / "Roaming"
        return base / "NibbleSearch" / "state.json"

    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "NibbleSearch" / "state.json"

    xdg = os.environ.get("XDG_DATA_HOME", "").strip()
    base = Path(xdg).expanduser() if xdg else Path.home() / ".local" / "share"
    return base / "nibble-search" / "state.json"


def hash_password(password: str, iterations: int = PBKDF2_ITERATIONS) -> str:
    """Hash a password with a random 16-byte salt using PBKDF2-HMAC-SHA256."""
    if not password:
        raise ValueError("Password cannot be empty.")
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"{PBKDF2_ALGORITHM}${iterations}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a password against a stored PBKDF2-HMAC-SHA256 hash in constant time."""
    if not password or not stored_hash:
        return False
    parts = stored_hash.split("$")
    if len(parts) != 4 or parts[0] != PBKDF2_ALGORITHM:
        return False
    try:
        iterations = int(parts[1])
        salt = bytes.fromhex(parts[2])
        expected = bytes.fromhex(parts[3])
    except ValueError:
        return False
    if iterations < 1 or not salt or not expected:
        return False
    candidate = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(candidate, expected)


def _validate_username(username: str) -> str:
    cleaned = username.strip()
    if not _USERNAME_RE.match(cleaned):
        raise ValueError(
            "Username must be 3–32 characters, start with a letter or digit, "
            "and use only letters, digits, '.', '_', or '-'."
        )
    if cleaned.lower() in _RESERVED_KEYS:
        raise ValueError("That username is reserved. Please choose another.")
    return cleaned


def _scope_key(scope: str) -> str:
    if scope == SCOPE_GUEST:
        return SCOPE_GUEST
    return scope.strip().lower()


class AppStore:
    """Thread-safe repository for accounts, global policy, and per-account overrides."""

    def __init__(self, path: Optional[Path] = None) -> None:
        self.path: Path = Path(path) if path is not None else default_state_path()
        self._lock = threading.RLock()
        self._accounts: List[Account] = []
        self._global_policy: SafetyPolicy = default_global_policy()
        self._account_policies: Dict[str, SafetyPolicy] = {}
        self._current_user: Optional[UserSession] = None
        self.recovered_from_corrupt: bool = False
        self.load()

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------
    def load(self) -> None:
        """Load saved state from disk, falling back cleanly to defaults if missing/corrupt."""
        with self._lock:
            self._accounts = []
            self._global_policy = default_global_policy()
            self._account_policies = {}
            self.recovered_from_corrupt = False

            if not self.path.exists():
                return

            try:
                raw = self.path.read_text(encoding="utf-8")
                data = json.loads(raw)
                if not isinstance(data, dict):
                    raise ValueError("Root JSON value must be an object.")
            except (OSError, ValueError, json.JSONDecodeError):
                self._backup_corrupt_file()
                self.recovered_from_corrupt = True
                return

            raw_accounts = data.get("accounts", [])
            if isinstance(raw_accounts, list):
                seen = set()
                for item in raw_accounts:
                    if not isinstance(item, dict):
                        continue
                    uname = str(item.get("username", "")).strip()
                    phash = str(item.get("password_hash", ""))
                    if not uname or not phash or uname.lower() in seen:
                        continue
                    seen.add(uname.lower())
                    self._accounts.append(Account.from_dict(item))

            raw_global = data.get("global_policy")
            if isinstance(raw_global, dict):
                self._global_policy = SafetyPolicy.from_dict(raw_global)

            raw_overrides = data.get("account_policies", {})
            if isinstance(raw_overrides, dict):
                for key, pol in raw_overrides.items():
                    if isinstance(key, str) and isinstance(pol, dict):
                        normalized_key = SCOPE_GUEST if key == SCOPE_GUEST else key.lower()
                        self._account_policies[normalized_key] = SafetyPolicy.from_dict(pol)

    def _backup_corrupt_file(self) -> None:
        backup = self.path.with_suffix(self.path.suffix + ".corrupt")
        try:
            os.replace(self.path, backup)
        except OSError:
            pass

    def save(self) -> None:
        """Persist state atomically to disk with owner-only file permissions on POSIX."""
        with self._lock:
            payload: Dict[str, Any] = {
                "schema_version": SCHEMA_VERSION,
                "accounts": [acc.to_dict() for acc in self._accounts],
                "global_policy": self._global_policy.to_dict(),
                "account_policies": {
                    key: pol.to_dict() for key, pol in self._account_policies.items()
                },
            }
            self.path.parent.mkdir(parents=True, exist_ok=True)
            serialized = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"

            fd, tmp_name = tempfile.mkstemp(
                prefix=f".{self.path.name}.", suffix=".tmp", dir=str(self.path.parent)
            )
            tmp_path = Path(tmp_name)
            try:
                if os.name == "posix":
                    os.fchmod(fd, 0o600)
                with os.fdopen(fd, "w", encoding="utf-8") as handle:
                    handle.write(serialized)
                    handle.flush()
                    os.fsync(handle.fileno())
                os.replace(tmp_path, self.path)
            except Exception:
                try:
                    tmp_path.unlink()
                except OSError:
                    pass
                raise

    # ------------------------------------------------------------------
    # Accounts & Session
    # ------------------------------------------------------------------
    @property
    def current_user(self) -> Optional[UserSession]:
        with self._lock:
            return self._current_user

    def is_admin_signed_in(self) -> bool:
        with self._lock:
            return bool(self._current_user and self._current_user.is_admin)

    def has_admin(self) -> bool:
        with self._lock:
            return any(acc.is_admin for acc in self._accounts)

    def list_accounts(self) -> List[UserSession]:
        with self._lock:
            return [UserSession(username=a.username, role=a.role) for a in self._accounts]

    def create_admin(self, username: str, password: str, sign_in: bool = True) -> UserSession:
        """Create the initial administrator account (only allowed when no admin exists)."""
        with self._lock:
            if self.has_admin():
                raise ValueError("An administrator account already exists.")
            cleaned_user = _validate_username(username)
            if len(password) < 6:
                raise ValueError("Admin password must be at least 6 characters long.")
            if any(a.username.lower() == cleaned_user.lower() for a in self._accounts):
                raise ValueError("That username is already taken.")

            account = Account(
                username=cleaned_user,
                password_hash=hash_password(password),
                role=ROLE_ADMIN,
            )
            self._accounts.append(account)
            session = UserSession(username=account.username, role=account.role)
            if sign_in:
                self._current_user = session
            self.save()
            return session

    def register_user(self, username: str, password: str, sign_in: bool = True) -> UserSession:
        """Create a standard (non-admin) browser account."""
        with self._lock:
            cleaned_user = _validate_username(username)
            if len(password) < 4:
                raise ValueError("Password must be at least 4 characters long.")
            if any(a.username.lower() == cleaned_user.lower() for a in self._accounts):
                raise ValueError("That username is already taken. Choose another one.")

            account = Account(
                username=cleaned_user,
                password_hash=hash_password(password),
                role=ROLE_USER,
            )
            self._accounts.append(account)
            session = UserSession(username=account.username, role=account.role)
            if sign_in:
                self._current_user = session
            self.save()
            return session

    def authenticate(self, username: str, password: str) -> Optional[UserSession]:
        """Verify credentials and set current_user on success."""
        cleaned = username.strip().lower()
        with self._lock:
            matched = next(
                (acc for acc in self._accounts if acc.username.lower() == cleaned),
                None,
            )
            if matched is None or not verify_password(password, matched.password_hash):
                return None
            session = UserSession(username=matched.username, role=matched.role)
            self._current_user = session
            return session

    def change_password(self, username: str, current_password: str, new_password: str) -> None:
        """Update an account's password after verifying the current password."""
        cleaned = username.strip().lower()
        with self._lock:
            account = next(
                (acc for acc in self._accounts if acc.username.lower() == cleaned),
                None,
            )
            if account is None or not verify_password(current_password, account.password_hash):
                raise ValueError("Current password is incorrect.")
            min_len = 6 if account.is_admin else 4
            if len(new_password) < min_len:
                raise ValueError(f"New password must be at least {min_len} characters long.")
            account.password_hash = hash_password(new_password)
            self.save()

    def sign_out(self) -> None:
        with self._lock:
            self._current_user = None

    # ------------------------------------------------------------------
    # Policies (Global & Per-Account Overrides)
    # ------------------------------------------------------------------
    def has_custom_policy(self, scope: str) -> bool:
        if scope == SCOPE_ALL:
            return False
        with self._lock:
            return _scope_key(scope) in self._account_policies

    def get_effective_policy(self, username: Optional[str] = None) -> SafetyPolicy:
        """Return a thread-safe cloned snapshot of the effective policy for a user or guest."""
        with self._lock:
            if username is None:
                user = self._current_user
                key = user.username.lower() if user else SCOPE_GUEST
            else:
                key = SCOPE_GUEST if username == SCOPE_GUEST else username.strip().lower()
            source = self._account_policies.get(key, self._global_policy)
            return source.clone()

    def get_policy_for_scope(self, scope: str) -> SafetyPolicy:
        """Return a cloned snapshot of the policy shown for the selected admin scope."""
        with self._lock:
            if scope == SCOPE_ALL:
                return self._global_policy.clone()
            key = _scope_key(scope)
            return self._account_policies.get(key, self._global_policy).clone()

    def _mutable_policy(self, scope: str) -> SafetyPolicy:
        if scope == SCOPE_ALL:
            return self._global_policy
        key = _scope_key(scope)
        if key not in self._account_policies:
            self._account_policies[key] = self._global_policy.clone()
        return self._account_policies[key]

    def reset_account_policy(self, scope: str) -> None:
        if scope == SCOPE_ALL:
            return
        with self._lock:
            key = _scope_key(scope)
            if key in self._account_policies:
                del self._account_policies[key]
                self.save()

    def set_policy_flag(self, scope: str, flag_name: str, enabled: bool) -> None:
        if flag_name not in _VALID_POLICY_FLAGS:
            raise ValueError(f"Unknown policy flag: {flag_name}")
        with self._lock:
            pol = self._mutable_policy(scope)
            setattr(pol, flag_name, bool(enabled))
            self.save()

    def add_blocked_domain(self, scope: str, raw_domain: str) -> bool:
        cleaned = clean_domain_rule(raw_domain)
        if not cleaned or "." not in cleaned:
            return False
        with self._lock:
            pol = self._mutable_policy(scope)
            if cleaned not in pol.blocked_domains:
                pol.blocked_domains.append(cleaned)
                self.save()
                return True
            return False

    def remove_blocked_domain(self, scope: str, domain: str) -> None:
        with self._lock:
            pol = self._mutable_policy(scope)
            pol.blocked_domains = [d for d in pol.blocked_domains if d != domain]
            self.save()

    def clear_blocked_domains(self, scope: str) -> None:
        with self._lock:
            pol = self._mutable_policy(scope)
            pol.blocked_domains.clear()
            self.save()

    def add_blocked_keyword(self, scope: str, raw_keyword: str) -> bool:
        cleaned = raw_keyword.strip().lower()
        if not cleaned:
            return False
        with self._lock:
            pol = self._mutable_policy(scope)
            if cleaned not in pol.blocked_keywords:
                pol.blocked_keywords.append(cleaned)
                self.save()
                return True
            return False

    def remove_blocked_keyword(self, scope: str, keyword: str) -> None:
        with self._lock:
            pol = self._mutable_policy(scope)
            pol.blocked_keywords = [k for k in pol.blocked_keywords if k != keyword]
            self.save()

    def clear_blocked_keywords(self, scope: str) -> None:
        with self._lock:
            pol = self._mutable_policy(scope)
            pol.blocked_keywords.clear()
            self.save()

    def add_bookmark(self, scope: str, title: str, raw_url: str, desc: str = "") -> bool:
        clean_title = title.strip()
        clean_url = raw_url.strip()
        if not clean_title or not clean_url or not looks_like_url(clean_url):
            return False
        normalized = normalize_url(clean_url)
        if not normalized.lower().startswith(("http://", "https://")) or not extract_hostname(normalized):
            return False
        badge = "".join(ch for ch in clean_title.upper() if ch.isalnum())[:3] or "WEB"
        with self._lock:
            pol = self._mutable_policy(scope)
            pol.safe_bookmarks.append(
                Bookmark(
                    title=clean_title,
                    desc=desc.strip() or "Admin-approved safe learning & browsing resource",
                    url=normalized,
                    badge=badge,
                    accent="#10b981",
                )
            )
            self.save()
            return True

    def remove_bookmark(self, scope: str, index: int) -> None:
        with self._lock:
            pol = self._mutable_policy(scope)
            if 0 <= index < len(pol.safe_bookmarks):
                pol.safe_bookmarks.pop(index)
                self.save()

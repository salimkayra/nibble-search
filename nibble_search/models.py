"""Data models and default safety configuration for Nibble Search."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List

SCOPE_ALL = "__ALL__"
SCOPE_GUEST = "__GUEST__"
ROLE_ADMIN = "admin"
ROLE_USER = "user"


@dataclass
class Bookmark:
    """A curated or admin-approved safe website bookmark / allowlist entry."""

    title: str
    desc: str
    url: str
    badge: str = "WEB"
    accent: str = "#10b981"

    def clone(self) -> Bookmark:
        return Bookmark(
            title=self.title,
            desc=self.desc,
            url=self.url,
            badge=self.badge,
            accent=self.accent,
        )

    def to_dict(self) -> Dict[str, str]:
        return {
            "title": self.title,
            "desc": self.desc,
            "url": self.url,
            "badge": self.badge,
            "accent": self.accent,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> Bookmark:
        return cls(
            title=str(data.get("title", "Untitled")).strip() or "Untitled",
            desc=str(data.get("desc", "Admin-approved safe learning resource")).strip(),
            url=str(data.get("url", "")).strip(),
            badge=str(data.get("badge", "WEB")).strip() or "WEB",
            accent=str(data.get("accent", "#10b981")).strip() or "#10b981",
        )


@dataclass
class SafetyPolicy:
    """Safety shield switches, filter rules, and approved bookmarks for a scope."""

    master_shield: bool = True
    safe_search: bool = True
    domain_filter: bool = True
    keyword_filter: bool = True
    allowlist_only: bool = False
    blocked_domains: List[str] = field(default_factory=list)
    blocked_keywords: List[str] = field(default_factory=list)
    safe_bookmarks: List[Bookmark] = field(default_factory=list)

    def active_rule_count(self) -> int:
        domains = sum(1 for d in self.blocked_domains if d.strip())
        keywords = sum(1 for k in self.blocked_keywords if k.strip())
        return domains + keywords

    def clone(self) -> SafetyPolicy:
        return SafetyPolicy(
            master_shield=self.master_shield,
            safe_search=self.safe_search,
            domain_filter=self.domain_filter,
            keyword_filter=self.keyword_filter,
            allowlist_only=self.allowlist_only,
            blocked_domains=list(self.blocked_domains),
            blocked_keywords=list(self.blocked_keywords),
            safe_bookmarks=[bm.clone() for bm in self.safe_bookmarks],
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "master_shield": self.master_shield,
            "safe_search": self.safe_search,
            "domain_filter": self.domain_filter,
            "keyword_filter": self.keyword_filter,
            "allowlist_only": self.allowlist_only,
            "blocked_domains": list(self.blocked_domains),
            "blocked_keywords": list(self.blocked_keywords),
            "safe_bookmarks": [bm.to_dict() for bm in self.safe_bookmarks],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> SafetyPolicy:
        raw_bookmarks = data.get("safe_bookmarks", [])
        bookmarks: List[Bookmark] = []
        if isinstance(raw_bookmarks, list):
            for item in raw_bookmarks:
                if isinstance(item, dict) and str(item.get("url", "")).strip():
                    bookmarks.append(Bookmark.from_dict(item))

        raw_domains = data.get("blocked_domains", [])
        domains = (
            [str(d).strip().lower() for d in raw_domains if str(d).strip()]
            if isinstance(raw_domains, list)
            else []
        )

        raw_keywords = data.get("blocked_keywords", [])
        keywords = (
            [str(k).strip().lower() for k in raw_keywords if str(k).strip()]
            if isinstance(raw_keywords, list)
            else []
        )

        return cls(
            master_shield=bool(data.get("master_shield", True)),
            safe_search=bool(data.get("safe_search", True)),
            domain_filter=bool(data.get("domain_filter", True)),
            keyword_filter=bool(data.get("keyword_filter", True)),
            allowlist_only=bool(data.get("allowlist_only", False)),
            blocked_domains=domains,
            blocked_keywords=keywords,
            safe_bookmarks=bookmarks,
        )


@dataclass
class Account:
    """Stored browser account with salted PBKDF2 password hash."""

    username: str
    password_hash: str
    role: str = ROLE_USER

    @property
    def is_admin(self) -> bool:
        return self.role == ROLE_ADMIN

    def to_dict(self) -> Dict[str, str]:
        return {
            "username": self.username,
            "password_hash": self.password_hash,
            "role": self.role,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> Account:
        role = str(data.get("role", ROLE_USER))
        if role not in (ROLE_ADMIN, ROLE_USER):
            role = ROLE_USER
        return cls(
            username=str(data["username"]).strip(),
            password_hash=str(data["password_hash"]),
            role=role,
        )


@dataclass(frozen=True)
class UserSession:
    """Active signed-in user representation (excludes password hash)."""

    username: str
    role: str

    @property
    def is_admin(self) -> bool:
        return self.role == ROLE_ADMIN


@dataclass(frozen=True)
class SafetyResult:
    """Outcome of evaluating an input string or URL against a SafetyPolicy."""

    blocked: bool
    reason: str = ""
    matched_rule: str = ""


def default_bookmarks() -> List[Bookmark]:
    """Curated safe coding and learning sites (all open natively in-app)."""
    return [
        Bookmark(
            title="Wikipedia",
            desc="Free online encyclopedia for research and learning",
            url="https://en.wikipedia.org/wiki/Main_Page",
            badge="W",
            accent="#38bdf8",
        ),
        Bookmark(
            title="MDN Web Docs",
            desc="Official documentation for HTML, CSS, and JavaScript",
            url="https://developer.mozilla.org/en-US/",
            badge="MDN",
            accent="#818cf8",
        ),
        Bookmark(
            title="W3Schools",
            desc="Interactive web development tutorials and Tryit editors",
            url="https://www.w3schools.com/",
            badge="</>",
            accent="#34d399",
        ),
        Bookmark(
            title="Python.org",
            desc="Official Python programming language guides and docs",
            url="https://www.python.org/",
            badge="Py",
            accent="#fbbf24",
        ),
        Bookmark(
            title="Scratch",
            desc="Create stories, games, and animations with block coding",
            url="https://scratch.mit.edu/",
            badge="S",
            accent="#fb923c",
        ),
        Bookmark(
            title="Khan Academy",
            desc="Free courses in math, science, and computer programming",
            url="https://www.khanacademy.org/",
            badge="KA",
            accent="#2dd4bf",
        ),
    ]


def default_global_policy() -> SafetyPolicy:
    """Returns a fresh copy of the default global safety policy."""
    return SafetyPolicy(
        master_shield=True,
        safe_search=True,
        domain_filter=True,
        keyword_filter=True,
        allowlist_only=False,
        blocked_domains=[
            "bad-example.com",
            "unsafe-site.org",
            "malware-test.net",
        ],
        blocked_keywords=[
            "badword",
            "profanity",
            "curse",
            "swearword",
            "naughtyword",
            "vulgar",
        ],
        safe_bookmarks=default_bookmarks(),
    )

"""URL helpers, SafeSearch enforcement, and Safety Shield evaluation logic."""

from __future__ import annotations

import re
from typing import Optional
from urllib.parse import parse_qsl, quote_plus, unquote_plus, urlencode, urlsplit, urlunsplit

from nibble_search.models import SafetyPolicy, SafetyResult

ALLOWED_WEB_SCHEMES = frozenset({"http", "https"})
SAFE_INTERNAL_SCHEMES = frozenset({"about"})
SAFE_SUBRESOURCE_SCHEMES = frozenset({"http", "https", "about", "data", "blob"})
EXPLICIT_NON_SLASH_SCHEMES = frozenset({"javascript", "vbscript", "data", "blob", "about", "mailto", "tel"})

_SCHEME_SLASH_RE = re.compile(r"^([a-zA-Z][a-zA-Z0-9+.-]*)://")
_SCHEME_COLON_RE = re.compile(r"^([a-zA-Z][a-zA-Z0-9+.-]*):")
_DOMAIN_PATTERN_RE = re.compile(
    r"^[a-zA-Z0-9](?:[a-zA-Z0-9-]*[a-zA-Z0-9])?"
    r"(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]*[a-zA-Z0-9])?)+"
    r"(?::\d{1,5})?(?:[/?#].*)?$"
)
_GOOGLE_HOST_RE = re.compile(r"^(?:www\.)?google\.(?:[a-z]{2,3})(?:\.[a-z]{2})?$")


def _extract_explicit_scheme(text: str) -> Optional[str]:
    m = _SCHEME_SLASH_RE.match(text)
    if m:
        return m.group(1).lower()
    m = _SCHEME_COLON_RE.match(text)
    if m and m.group(1).lower() in EXPLICIT_NON_SLASH_SCHEMES:
        return m.group(1).lower()
    return None


def looks_like_url(raw_input: str) -> bool:
    """Return True if the input looks like a web address or explicit URL scheme."""
    cleaned = raw_input.strip()
    if not cleaned or any(ch.isspace() for ch in cleaned):
        return False
    if _extract_explicit_scheme(cleaned) is not None:
        return True
    if "." not in cleaned:
        return False
    return bool(_DOMAIN_PATTERN_RE.match(cleaned))


def normalize_url(raw_input: str) -> str:
    """Ensure a URL string includes a scheme (defaulting to https://)."""
    cleaned = raw_input.strip()
    if _extract_explicit_scheme(cleaned) is not None:
        return cleaned
    return f"https://{cleaned}"


def strip_www(hostname: str) -> str:
    """Normalize a hostname by lowercasing, trimming trailing dots, and stripping www."""
    host = hostname.strip().lower().rstrip(".")
    if host.startswith("www."):
        host = host[4:]
    return host


def clean_domain_rule(raw_domain: str) -> str:
    """Normalize a user-entered domain rule into a bare lowercase hostname."""
    text = raw_domain.strip().lower()
    if not text:
        return ""
    if "://" in text:
        host = extract_hostname(text)
        return strip_www(host)
    text = re.split(r"[/?#]", text, maxsplit=1)[0]
    text = text.split("@")[-1]
    text = text.split(":", 1)[0]
    return strip_www(text)


def extract_hostname(url: str) -> str:
    """Extract the normalized lowercase hostname from a URL string."""
    try:
        parsed = urlsplit(url.strip())
    except ValueError:
        return ""
    return (parsed.hostname or "").strip().lower().rstrip(".")


def is_domain_match(hostname: str, rule_domain: str) -> bool:
    """Return True if hostname equals rule_domain or is a subdomain of it."""
    clean_host = strip_www(hostname)
    clean_rule = clean_domain_rule(rule_domain)
    if not clean_host or not clean_rule:
        return False
    return clean_host == clean_rule or clean_host.endswith("." + clean_rule)


def _decode_for_scan(text: str) -> str:
    """Decode percent-encoded strings up to two passes to catch encoded keywords."""
    decoded = text
    for _ in range(2):
        nxt = unquote_plus(decoded)
        if nxt == decoded:
            break
        decoded = nxt
    return decoded


def _keyword_matches(text: str, keyword: str) -> bool:
    escaped = re.escape(keyword)
    prefix = r"\b" if re.match(r"\w", keyword[0]) else r"(?<!\w)"
    suffix = r"\b" if re.match(r"\w", keyword[-1]) else r"(?!\w)"
    pattern = re.compile(f"{prefix}{escaped}{suffix}", re.IGNORECASE)
    return bool(pattern.search(text))


def _domain_token_in_text(text: str, domain_rule: str) -> bool:
    escaped = re.escape(domain_rule)
    pattern = re.compile(rf"(?:^|[^a-z0-9-])(?:[a-z0-9-]+\.)*{escaped}(?:$|[^a-z0-9-])", re.IGNORECASE)
    return bool(pattern.search(text))


def is_allowed_bookmark_host(hostname: str, policy: SafetyPolicy) -> bool:
    """Return True if hostname matches any bookmark domain in the active policy."""
    if not hostname:
        return False
    for bm in policy.safe_bookmarks:
        bm_host = extract_hostname(normalize_url(bm.url))
        if bm_host and is_domain_match(hostname, bm_host):
            return True
    return False


def evaluate_safety(raw_input: str, policy: SafetyPolicy) -> SafetyResult:
    """Evaluate a raw address-bar entry, search query, or top-level URL."""
    cleaned = raw_input.strip()
    if not cleaned:
        return SafetyResult(blocked=False)

    explicit_scheme = _extract_explicit_scheme(cleaned)
    if explicit_scheme is not None:
        if explicit_scheme == "about" and cleaned.lower() in ("about:blank", "about:srcdoc"):
            return SafetyResult(blocked=False)
        if explicit_scheme not in ALLOWED_WEB_SCHEMES:
            return SafetyResult(
                blocked=True,
                reason="Only standard web addresses (http:// and https://) can be opened in Nibble Search.",
                matched_rule=f'Scheme: "{explicit_scheme}:"',
            )

    if not policy.master_shield:
        return SafetyResult(blocked=False)

    is_url = looks_like_url(cleaned)
    normalized = normalize_url(cleaned) if is_url else None
    hostname = extract_hostname(normalized) if normalized else ""

    # 1. Strict Allowlist-Only Mode
    if policy.allowlist_only:
        if not is_url or not hostname:
            return SafetyResult(
                blocked=True,
                reason="Strict Allowlist-Only Mode is active for your account. General searches are disabled.",
                matched_rule="Policy: Allowlist-Only Mode",
            )
        if not is_allowed_bookmark_host(hostname, policy):
            return SafetyResult(
                blocked=True,
                reason="This site is not on your account's Approved Safe Sites allowlist.",
                matched_rule=f'Unapproved Domain: "{hostname}"',
            )

    decoded = _decode_for_scan(cleaned)
    scan_candidates = (cleaned, decoded) if decoded != cleaned else (cleaned,)

    # 2. Keyword / Bad-Word Filter
    if policy.keyword_filter:
        for kw in policy.blocked_keywords:
            trimmed_kw = kw.strip()
            if not trimmed_kw:
                continue
            if any(_keyword_matches(candidate, trimmed_kw) for candidate in scan_candidates):
                return SafetyResult(
                    blocked=True,
                    reason="Your search query or URL contained a restricted keyword.",
                    matched_rule=f'Keyword: "{trimmed_kw}"',
                )

    # 3. Domain Blocker
    if policy.domain_filter:
        for domain in policy.blocked_domains:
            clean_rule = clean_domain_rule(domain)
            if not clean_rule:
                continue
            if (hostname and is_domain_match(hostname, clean_rule)) or any(
                _domain_token_in_text(candidate, clean_rule) for candidate in scan_candidates
            ):
                return SafetyResult(
                    blocked=True,
                    reason="This website domain is on your blocked sites list.",
                    matched_rule=f'Domain: "{clean_rule}"',
                )

    return SafetyResult(blocked=False)


def evaluate_subresource_url(url: str, policy: SafetyPolicy) -> SafetyResult:
    """Fast domain and scheme filter for sub-resources and embedded subframes.

    Allows benign inline schemes (about:, data:, blob:) and third-party CDNs so
    approved interactive pages (like W3Schools Tryit editors) render properly,
    while still blocking requests to explicitly blocked domains.
    """
    cleaned = url.strip()
    if not cleaned:
        return SafetyResult(blocked=False)

    scheme = _extract_explicit_scheme(cleaned)
    if scheme is not None and scheme not in SAFE_SUBRESOURCE_SCHEMES:
        return SafetyResult(
            blocked=True,
            reason="Unsupported sub-resource scheme.",
            matched_rule=f'Scheme: "{scheme}:"',
        )

    if scheme in ("about", "data", "blob"):
        return SafetyResult(blocked=False)

    if not policy.master_shield or not policy.domain_filter:
        return SafetyResult(blocked=False)

    hostname = extract_hostname(cleaned)
    if not hostname:
        return SafetyResult(blocked=False)

    for domain in policy.blocked_domains:
        clean_rule = clean_domain_rule(domain)
        if clean_rule and is_domain_match(hostname, clean_rule):
            return SafetyResult(
                blocked=True,
                reason="Sub-resource domain is on the blocked sites list.",
                matched_rule=f'Domain: "{clean_rule}"',
            )

    return SafetyResult(blocked=False)


def enforce_safesearch_url(url: str, policy: SafetyPolicy) -> Optional[str]:
    """Return a rewritten URL with SafeSearch forced, or None if no change needed."""
    if not policy.master_shield or not policy.safe_search:
        return None

    try:
        parts = urlsplit(url)
    except ValueError:
        return None

    if parts.scheme.lower() not in ALLOWED_WEB_SCHEMES:
        return None

    host = (parts.hostname or "").lower().rstrip(".")
    path = parts.path.lower()
    params = parse_qsl(parts.query, keep_blank_values=True)
    param_map = {k.lower(): v for k, v in params}

    required_key: Optional[str] = None
    required_val: Optional[str] = None

    if _GOOGLE_HOST_RE.match(host) and (path in ("/search", "/images") or "q" in param_map):
        if "q" in param_map or path == "/search":
            required_key, required_val = "safe", "active"
    elif strip_www(host) == "duckduckgo.com" and "q" in param_map:
        required_key, required_val = "kp", "1"
    elif strip_www(host) == "bing.com" and path in ("/search", "/images/search", "/videos/search"):
        required_key, required_val = "adlt", "strict"

    if not required_key or required_val is None:
        return None

    if param_map.get(required_key, "").lower() == required_val:
        return None

    updated = [(k, v) for k, v in params if k.lower() != required_key]
    updated.append((required_key, required_val))
    new_query = urlencode(updated, doseq=True)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, new_query, parts.fragment))


def build_navigation_target(raw_input: str, policy: SafetyPolicy) -> str:
    """Convert a validated address-bar input into a concrete https/http URL."""
    cleaned = raw_input.strip()
    if looks_like_url(cleaned):
        url = normalize_url(cleaned)
        rewritten = enforce_safesearch_url(url, policy)
        return rewritten or url

    encoded = quote_plus(cleaned)
    safe_param = "&safe=active" if (policy.master_shield and policy.safe_search) else ""
    return f"https://www.google.com/search?q={encoded}{safe_param}"

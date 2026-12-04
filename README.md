# Nibble Search (Desktop Safe Browser)

**Powered by NibbleStudios.dev**

A kid-friendly Python desktop browser built with **PySide6 (`QWebEngineView`)**, local domain/keyword/allowlist safety filtering, per-account policies, and a **100% offline Coding Helper + approval-gated Project Files editor**.

> Because websites load as standard **top-level pages** inside `QWebEngineView` (rather than inside an HTML `<iframe>`), educational sites such as **W3Schools**, **Python.org**, **Scratch**, and **Khan Academy** work natively—including W3Schools' "Try it Yourself" tabs—while keeping standard browser security headers and OS network/proxy policies completely intact.

## Features

- **Native Multi-Tab Browser (`PySide6` / Qt WebEngine)**
  - Curated Safe Coding & Learning Home Dashboard (Wikipedia, MDN Web Docs, W3Schools, Python.org, Scratch, Khan Academy).
  - `target="_blank"` links (such as W3Schools Tryit editors) open inside new filtered tabs.
  - Standard Chromium networking and security sandbox (no header stripping, no proxy evasion, no TLS bypass).
- **Local Safety Shield**
  - Enforced on address-bar entries, searches, clicked links, redirects, back/forward history, and new tabs.
  - Sub-resource domain blocking via `QWebEngineUrlRequestInterceptor`.
  - Strict SafeSearch enforcement for Google (`safe=active`), DuckDuckGo (`kp=1`), and Bing (`adlt=strict`).
  - Word-boundary keyword filtering (with percent-decoding so simple URL encoding doesn't evade rules).
  - Strict Allowlist-Only mode restricting navigation to approved bookmark domains and their subdomains.
  - Restricts top-level navigation to `http://` and `https://` schemes (blocks `file://`, `javascript:`, `ftp://`, etc.).
- **Accounts & Per-Account Policies**
  - First-run **Admin Setup** (no hardcoded plaintext password in source code).
  - Local passwords hashed with salted **PBKDF2-HMAC-SHA256** (260,000 iterations) and verified in constant time.
  - Global default policy plus optional per-account and Guest policy overrides with one-click reset.
  - Atomic JSON persistence saved with owner-only permissions (`0600` on POSIX).
- **Offline Coding Helper & Project Folder Editor (`Ctrl+Shift+C`)**
  - **100% offline** — zero API keys and zero external network calls.
  - Respects Safety Shield blocked keywords (and still works when browsing is in Strict Allowlist-Only mode).
  - Built-in HTML, CSS, JavaScript, Python, debugging, and Git guides with copyable/insertable code snippets.
  - Static code analysis (**no code execution**): Python `ast.parse`, HTML `HTMLParser`, JSON `json.loads`, and CSS/JS brace & string checkers.
  - Commands: `/check`, `/explain`, `/format`, `/new <html|css|js|python|game|card>`, `/topics`, `/help`.
  - **Confined Project Editor:** restricted to a single chosen folder, blocks `..` path traversal, symlinks, dotfiles, ignored folders (`.git`, `.venv`, etc.), unsupported extensions, and files over 512 KiB.
  - **Explicit Save Confirmation:** every file creation, manual save, template, or formatting cleanup displays a color-highlighted **unified diff** dialog and only writes to disk after you click **Approve & Save**.

## Installation & Running

Requires **Python 3.9+** (`PySide6` is pinned `<6.9` on Python 3.9 and `>=6.6` on Python 3.10+).

```bash
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python3 main.py
# or:
python3 -m nibble_search
```

Optional flags / environment variables:
- `--state-file /path/to/state.json` (or `NIBBLE_SEARCH_STATE`) — store accounts & policies in a custom file.
- `--verbose-js` — print third-party webpage JavaScript console logs to the terminal (quiet by default).
- `--version` — print app version.

Linux runtime libraries (if Qt WebEngine reports missing `.so` files such as `libatomic.so.1` or `libxcb-cursor.so.0`):

```bash
# Rocky Linux / RHEL / Fedora
sudo dnf install libatomic xcb-util-cursor xcb-util-wm xcb-util-keysyms xcb-util-renderutil

# Ubuntu / Debian
sudo apt install libatomic1 libxcb-cursor0 libxcb-icccm4 libxcb-keysyms1 libxcb-render-util0
```

Default config file location:
- **Linux:** `~/.local/share/nibble-search/state.json` (respects `XDG_DATA_HOME`)
- **macOS:** `~/Library/Application Support/NibbleSearch/state.json`
- **Windows:** `%APPDATA%\NibbleSearch\state.json`

## Keyboard Shortcuts

| Shortcut | Action |
| --- | --- |
| `Ctrl+T` | Open new tab |
| `Ctrl+W` | Close current tab |
| `Ctrl+L` | Focus address bar |
| `Ctrl+R` / `F5` | Reload / stop page |
| `Alt+Left` / `Alt+Right` | Back / Forward |
| `Ctrl+Shift+C` | Toggle Offline Coding Helper sidebar |

## Running Tests

The core unit tests use only the Python standard library (`unittest`) and run even without `PySide6` installed:

```bash
python3 -m unittest discover -s tests -v
```

## GitHub Pages Site (`docs/`)

The `docs/` folder contains three self-contained static pages (zero external CDNs, zero iframes, and no download wrappers):

- `docs/index.html` — Project documentation, searchable offline coding guides, and teacher/IT security review checklist.
- `docs/chat.html` — **Nibble Bot**, a full-screen 100% offline coding tutor chatbot with multi-chat `localStorage` history, clickable follow-up chips, pasted-code static checking (`/check`, `/explain`, `/format`), starter templates (`/new <template>`), interactive `/quiz` mode, and automatic Safety Shield keyword sync.
- `docs/app.html` — Lightweight **HTML Web Edition** with local Safety Shield URL/search filtering, SafeSearch launching in normal browser tabs, first-run local Admin passcode protection (`localStorage` + salted SHA-256 via Web Crypto), offline Coding Helper chat, and diff-confirmed browser scratchpad editor.

To publish on GitHub Pages:

1. Push this repository to GitHub.
2. Open **Settings → Pages**.
3. Under **Build and deployment**, choose **Deploy from a branch**, select **`main`** and **`/docs`**, then click **Save**.

## Project Layout

- `docs/` — Static GitHub Pages documentation & interactive offline coding reference (`index.html`, `styles.css`, `app.js`, `.nojekyll`).
- `nibble_search/models.py` — Data classes (`Bookmark`, `SafetyPolicy`, `Account`, `UserSession`, `SafetyResult`) and defaults.
- `nibble_search/safety.py` — URL detection, normalization, SafeSearch enforcement, and Safety Shield evaluation.
- `nibble_search/storage.py` — Salted PBKDF2 password hashing and thread-safe atomic JSON `AppStore`.
- `nibble_search/workspace.py` — Path-confined local project folder manager with unified diff previews and confirmation guard.
- `nibble_search/coding_agent.py` — Offline coding tutor knowledge base, static checkers, file explainer, and starter templates.
- `nibble_search/browser_engine.py` — `SafeRequestInterceptor` and `SafeWebPage` (`PySide6.QtWebEngineCore`).
- `nibble_search/views.py` — `HomeView`, `BlockedView`, and `BrowserTab`.
- `nibble_search/agent_panel.py` — Collapsible Coding Helper sidebar, Project Files editor, and `DiffConfirmDialog`.
- `nibble_search/dialogs.py` — `AccountDialog` (first-run Admin setup, Sign In/Register, Change Password) and `SettingsDialog`.
- `nibble_search/main_window.py` — Top-level `MainWindow` chrome, tabs, and shortcuts.
- `nibble_search/theme.py` — Dark slate & emerald QSS stylesheet.
- `nibble_search/app.py` / `main.py` — Application entrypoint.
- `nibble_search_nibblestudios_dev.html` — Original single-file HTML version (kept untouched for reference).

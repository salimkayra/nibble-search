"""Native Qt views for the Home Dashboard, Blocked Screen, and Browser Tab."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Sequence

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QColor
from PySide6.QtWebEngineCore import QWebEngineProfile
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from nibble_search import APP_NAME, APP_ORG
from nibble_search.browser_engine import NewTabPageFactory, PolicyProvider, SafeWebPage
from nibble_search.models import Bookmark
from nibble_search.safety import build_navigation_target, evaluate_safety


def _safe_hex_color(value: str, fallback: str = "#10b981") -> str:
    color = QColor(value)
    return color.name() if color.isValid() else fallback


class _BookmarkCard(QPushButton):
    """Clickable safe-site bookmark card matching the original dark dashboard."""

    def __init__(self, bookmark: Bookmark, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("bookmarkCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMinimumHeight(86)

        accent = _safe_hex_color(bookmark.accent)
        root = QHBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(12)

        badge = QLabel(bookmark.badge[:3])
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setFixedSize(42, 42)
        badge.setStyleSheet(
            f"background-color: rgba(15, 23, 42, 0.9);"
            f"color: {accent};"
            f"border: 1px solid {accent};"
            f"border-radius: 11px;"
            f"font-family: 'JetBrains Mono', 'DejaVu Sans Mono', monospace;"
            f"font-size: 13px; font-weight: 700;"
        )
        badge.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        root.addWidget(badge, 0, Qt.AlignmentFlag.AlignTop)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(4)

        title_row = QHBoxLayout()
        title_row.setContentsMargins(0, 0, 0, 0)
        title_lbl = QLabel(bookmark.title)
        title_lbl.setStyleSheet("font-size: 14px; font-weight: 700; color: #f8fafc; background: transparent;")
        title_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        arrow_lbl = QLabel("›")
        arrow_lbl.setStyleSheet("font-size: 15px; color: #64748b; background: transparent;")
        arrow_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        title_row.addWidget(title_lbl, 1)
        title_row.addWidget(arrow_lbl, 0)
        text_col.addLayout(title_row)

        desc_lbl = QLabel(bookmark.desc)
        desc_lbl.setWordWrap(True)
        desc_lbl.setStyleSheet("font-size: 12px; color: #94a3b8; background: transparent;")
        desc_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        text_col.addWidget(desc_lbl)
        text_col.addStretch(1)

        root.addLayout(text_col, 1)
        self.setToolTip(bookmark.url)


class HomeView(QWidget):
    """Curated safe home dashboard with built-in search and learning bookmarks."""

    navigate_requested = Signal(str)
    manage_rules_requested = Signal()
    open_coding_helper_requested = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("homeView")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        outer.addWidget(scroll)

        canvas = QWidget()
        canvas.setObjectName("homeView")
        scroll.setWidget(canvas)

        canvas_layout = QHBoxLayout(canvas)
        canvas_layout.setContentsMargins(24, 36, 24, 36)
        canvas_layout.addStretch(1)

        container = QWidget()
        container.setMaximumWidth(900)
        container.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        col = QVBoxLayout(container)
        col.setSpacing(28)
        canvas_layout.addWidget(container, 10)
        canvas_layout.addStretch(1)

        # Hero header
        hero = QVBoxLayout()
        hero.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        hero.setSpacing(10)

        logo = QLabel("NS")
        logo.setFixedSize(58, 58)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setStyleSheet(
            "background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #10b981, stop:1 #0d9488);"
            "color: #ffffff; border-radius: 16px; font-size: 22px; font-weight: 800;"
        )
        hero.addWidget(logo, 0, Qt.AlignmentFlag.AlignHCenter)

        title = QLabel(APP_NAME)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 32px; font-weight: 800; color: #ffffff;")
        hero.addWidget(title)

        brand = QLabel(f"POWERED BY {APP_ORG.upper()}")
        brand.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand.setStyleSheet(
            "font-size: 11px; font-weight: 700; color: #34d399; letter-spacing: 2px;"
        )
        hero.addWidget(brand)

        subtitle = QLabel(
            "Explore W3Schools, coding docs, encyclopedias, and learning sites directly "
            "inside a native browser window protected by your local safety filter."
        )
        subtitle.setWordWrap(True)
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setMaximumWidth(580)
        subtitle.setStyleSheet("font-size: 14px; color: #94a3b8;")
        hero.addWidget(subtitle, 0, Qt.AlignmentFlag.AlignHCenter)

        # Search bar
        search_box = QFrame()
        search_box.setObjectName("homeSearchBox")
        search_box.setMaximumWidth(660)
        search_box.setMinimumWidth(360)
        search_box.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        search_row = QHBoxLayout(search_box)
        search_row.setContentsMargins(14, 7, 8, 7)
        search_row.setSpacing(8)

        search_icon = QLabel("🔍")
        search_icon.setStyleSheet("color: #94a3b8; font-size: 14px; background: transparent;")
        search_row.addWidget(search_icon)

        self.search_input = QLineEdit()
        self.search_input.setObjectName("homeSearchInput")
        self.search_input.setPlaceholderText(
            "Search with Nibble Search or enter a safe URL (e.g., w3schools.com)..."
        )
        self.search_input.returnPressed.connect(self._submit_search)
        search_row.addWidget(self.search_input, 1)

        search_btn = QPushButton("Nibble Search")
        search_btn.setObjectName("primaryBtn")
        search_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        search_btn.clicked.connect(self._submit_search)
        search_row.addWidget(search_btn)

        hero.addSpacing(8)
        hero.addWidget(search_box, 0, Qt.AlignmentFlag.AlignHCenter)
        col.addLayout(hero)

        # Safe Bookmarks section
        bm_section = QVBoxLayout()
        bm_section.setSpacing(12)

        bm_header = QHBoxLayout()
        bm_title = QLabel("SAFE CODING & LEARNING BOOKMARKS")
        bm_title.setObjectName("sectionLabel")
        bm_hint = QLabel("Opens natively in-app (no iframe restrictions)")
        bm_hint.setStyleSheet("font-size: 11px; color: #64748b;")
        bm_header.addWidget(bm_title)
        bm_header.addStretch(1)
        bm_header.addWidget(bm_hint)
        bm_section.addLayout(bm_header)

        self._bookmarks_grid = QGridLayout()
        self._bookmarks_grid.setSpacing(12)
        bm_section.addLayout(self._bookmarks_grid)
        col.addLayout(bm_section)

        # Quick info footer card
        info_card = QFrame()
        info_card.setObjectName("infoCard")
        info_row = QHBoxLayout(info_card)
        info_row.setContentsMargins(18, 14, 18, 14)
        info_row.setSpacing(14)

        info_text = QLabel(
            "<b>Native Desktop Safety & Offline Coding Helper:</b> "
            "Every link, redirect, and new tab is checked against your local Safety Shield. "
            "Need help with HTML, CSS, JavaScript, or Python? Open the offline Coding Helper panel."
        )
        info_text.setWordWrap(True)
        info_text.setStyleSheet("font-size: 12px; color: #94a3b8; background: transparent;")
        info_row.addWidget(info_text, 1)

        helper_btn = QPushButton("</> Coding Helper")
        helper_btn.setObjectName("skyBtn")
        helper_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        helper_btn.clicked.connect(self.open_coding_helper_requested.emit)
        info_row.addWidget(helper_btn)

        rules_btn = QPushButton("Manage Rules")
        rules_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        rules_btn.clicked.connect(self.manage_rules_requested.emit)
        info_row.addWidget(rules_btn)

        col.addWidget(info_card)
        col.addStretch(1)

    def _submit_search(self) -> None:
        text = self.search_input.text().strip()
        if text:
            self.navigate_requested.emit(text)

    def set_bookmarks(self, bookmarks: Sequence[Bookmark]) -> None:
        while self._bookmarks_grid.count():
            item = self._bookmarks_grid.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        columns = 3
        for idx, bm in enumerate(bookmarks):
            card = _BookmarkCard(bm)
            target_url = bm.url
            card.clicked.connect(lambda _checked=False, u=target_url: self.navigate_requested.emit(u))
            self._bookmarks_grid.addWidget(card, idx // columns, idx % columns)

        for c in range(columns):
            self._bookmarks_grid.setColumnStretch(c, 1)


class BlockedView(QWidget):
    """Screen shown whenever a URL, search query, or clicked link violates Safety Shield."""

    go_home_requested = Signal()
    review_rules_requested = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("blockedView")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 24, 24, 24)
        outer.addStretch(1)

        center_row = QHBoxLayout()
        center_row.addStretch(1)

        card = QFrame()
        card.setObjectName("blockedCard")
        card.setMaximumWidth(540)
        card.setMinimumWidth(360)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(32, 32, 32, 32)
        layout.setSpacing(16)

        icon = QLabel("✕")
        icon.setFixedSize(62, 62)
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet(
            "background-color: rgba(244, 63, 94, 0.14);"
            "border: 1px solid rgba(244, 63, 94, 0.40);"
            "color: #fb7185; border-radius: 16px; font-size: 26px; font-weight: 800;"
        )
        layout.addWidget(icon, 0, Qt.AlignmentFlag.AlignHCenter)

        pill = QLabel("ACCESS RESTRICTED")
        pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pill.setStyleSheet(
            "background-color: rgba(244, 63, 94, 0.10);"
            "color: #fb7185; border: 1px solid rgba(244, 63, 94, 0.28);"
            "border-radius: 10px; padding: 3px 12px; font-size: 10px; font-weight: 700;"
        )
        layout.addWidget(pill, 0, Qt.AlignmentFlag.AlignHCenter)

        heading = QLabel("Blocked by Safety Shield")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        heading.setStyleSheet("font-size: 22px; font-weight: 800; color: #ffffff; background: transparent;")
        layout.addWidget(heading)

        self.reason_label = QLabel("This destination or search query triggered your safety filter rules.")
        self.reason_label.setWordWrap(True)
        self.reason_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.reason_label.setStyleSheet("font-size: 13px; color: #94a3b8; background: transparent;")
        layout.addWidget(self.reason_label)

        rule_box = QFrame()
        rule_box.setObjectName("ruleBox")
        rule_grid = QGridLayout(rule_box)
        rule_grid.setContentsMargins(14, 12, 14, 12)
        rule_grid.setHorizontalSpacing(12)
        rule_grid.setVerticalSpacing(8)

        lbl_in = QLabel("Attempted Input:")
        lbl_in.setStyleSheet("color: #64748b; font-size: 12px; background: transparent;")
        self.input_label = QLabel("")
        self.input_label.setWordWrap(True)
        self.input_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.input_label.setStyleSheet(
            "color: #cbd5e1; font-size: 12px; background: transparent;"
            "font-family: 'JetBrains Mono', 'DejaVu Sans Mono', monospace;"
        )

        lbl_rule = QLabel("Matched Rule:")
        lbl_rule.setStyleSheet("color: #64748b; font-size: 12px; background: transparent;")
        self.rule_label = QLabel("")
        self.rule_label.setWordWrap(True)
        self.rule_label.setStyleSheet(
            "color: #fb7185; font-size: 12px; font-weight: 700; background: transparent;"
            "font-family: 'JetBrains Mono', 'DejaVu Sans Mono', monospace;"
        )

        rule_grid.addWidget(lbl_in, 0, 0, Qt.AlignmentFlag.AlignTop)
        rule_grid.addWidget(self.input_label, 0, 1)
        rule_grid.addWidget(lbl_rule, 1, 0, Qt.AlignmentFlag.AlignTop)
        rule_grid.addWidget(self.rule_label, 1, 1)
        rule_grid.setColumnStretch(1, 1)
        layout.addWidget(rule_box)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        btn_row.addStretch(1)

        home_btn = QPushButton("Return to Safe Home")
        home_btn.setObjectName("primaryBtn")
        home_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        home_btn.clicked.connect(self.go_home_requested.emit)
        btn_row.addWidget(home_btn)

        self.rules_btn = QPushButton("🔒 Review Filter Rules")
        self.rules_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.rules_btn.clicked.connect(self.review_rules_requested.emit)
        btn_row.addWidget(self.rules_btn)
        btn_row.addStretch(1)
        layout.addLayout(btn_row)

        center_row.addWidget(card)
        center_row.addStretch(1)
        outer.addLayout(center_row)
        outer.addStretch(1)

    def set_details(self, attempted: str, reason: str, matched_rule: str) -> None:
        self.input_label.setText(attempted)
        self.reason_label.setText(reason)
        self.rule_label.setText(matched_rule)

    def set_admin_unlocked(self, is_admin: bool) -> None:
        self.rules_btn.setText("Review Filter Rules" if is_admin else "🔒 Review Filter Rules")


@dataclass
class _TabEntry:
    kind: str  # "home", "web", or "blocked"
    url: str = ""
    query: str = ""
    reason: str = ""
    rule: str = ""


class BrowserTab(QWidget):
    """Single browser tab switching cleanly between Home, WebEngine, and Blocked views."""

    state_changed = Signal()
    manage_rules_requested = Signal()
    open_coding_helper_requested = Signal()

    def __init__(
        self,
        profile: QWebEngineProfile,
        policy_provider: PolicyProvider,
        new_tab_factory: Optional[NewTabPageFactory] = None,
        start_in_web: bool = False,
        verbose_js: bool = False,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._policy_provider = policy_provider
        self._entries: List[_TabEntry] = []
        self._index: int = -1
        self._replaying_history: bool = False
        self._mode: str = "web" if start_in_web else "home"
        self._is_loading: bool = False
        self._page_title: str = "Loading..." if start_in_web else "Home"
        self._display_address: str = ""

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.stack = QStackedWidget()
        layout.addWidget(self.stack)

        # Index 0: Home dashboard
        self.home_view = HomeView()
        self.home_view.navigate_requested.connect(self.navigate_input)
        self.home_view.manage_rules_requested.connect(self.manage_rules_requested.emit)
        self.home_view.open_coding_helper_requested.connect(self.open_coding_helper_requested.emit)
        self.stack.addWidget(self.home_view)

        # Index 1: Progress bar + real top-level QWebEngineView
        web_container = QWidget()
        web_layout = QVBoxLayout(web_container)
        web_layout.setContentsMargins(0, 0, 0, 0)
        web_layout.setSpacing(0)

        self.progress_bar = QProgressBar()
        self.progress_bar.setObjectName("loadProgress")
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.hide()
        web_layout.addWidget(self.progress_bar)

        self.web_view = QWebEngineView()
        self.web_page = SafeWebPage(
            profile=profile,
            policy_provider=policy_provider,
            new_tab_factory=new_tab_factory,
            verbose_js=verbose_js,
            parent=self.web_view,
        )
        self.web_view.setPage(self.web_page)
        web_layout.addWidget(self.web_view, 1)
        self.stack.addWidget(web_container)

        # Index 2: Blocked screen
        self.blocked_view = BlockedView()
        self.blocked_view.go_home_requested.connect(lambda: self.show_home(record=True))
        self.blocked_view.review_rules_requested.connect(self.manage_rules_requested.emit)
        self.stack.addWidget(self.blocked_view)

        # Wire WebEngine signals
        self.web_page.navigation_blocked.connect(self._on_navigation_blocked)
        self.web_view.urlChanged.connect(self._on_url_changed)
        self.web_view.titleChanged.connect(self._on_title_changed)
        self.web_view.loadStarted.connect(self._on_load_started)
        self.web_view.loadProgress.connect(self._on_load_progress)
        self.web_view.loadFinished.connect(self._on_load_finished)

        if start_in_web:
            self.stack.setCurrentIndex(1)
        else:
            self.show_home(record=True)

    # ------------------------------------------------------------------
    # Public Properties
    # ------------------------------------------------------------------
    @property
    def mode(self) -> str:
        return self._mode

    @property
    def display_address(self) -> str:
        return self._display_address

    @property
    def tab_title(self) -> str:
        if self._mode == "home":
            return "Nibble Home"
        if self._mode == "blocked":
            return "Blocked"
        title = (self._page_title or "").strip()
        if not title or title == "about:blank":
            return self._display_address or "New Tab"
        return title[:28] + ("…" if len(title) > 28 else "")

    @property
    def is_loading(self) -> bool:
        return self._is_loading

    def can_go_back(self) -> bool:
        return self._index > 0

    def can_go_forward(self) -> bool:
        return 0 <= self._index < len(self._entries) - 1

    def refresh_policy_ui(self, bookmarks: Sequence[Bookmark], is_admin: bool) -> None:
        self.home_view.set_bookmarks(bookmarks)
        self.blocked_view.set_admin_unlocked(is_admin)

    # ------------------------------------------------------------------
    # History Helpers
    # ------------------------------------------------------------------
    def _push_entry(self, entry: _TabEntry) -> None:
        if 0 <= self._index < len(self._entries):
            current = self._entries[self._index]
            if current == entry:
                return
            if self._index < len(self._entries) - 1:
                self._entries = self._entries[: self._index + 1]
        self._entries.append(entry)
        self._index = len(self._entries) - 1

    def _apply_entry(self, entry: _TabEntry) -> None:
        if entry.kind == "home":
            self.show_home(record=False)
        elif entry.kind == "blocked":
            self.show_blocked(entry.query, entry.reason, entry.rule, record=False)
        else:
            # Always re-verify safety when stepping back/forward in case rules changed
            policy = self._policy_provider()
            safety = evaluate_safety(entry.url, policy)
            if safety.blocked:
                self.show_blocked(entry.url, safety.reason, safety.matched_rule, record=False)
                return
            self._replaying_history = True
            self._mode = "web"
            self._display_address = entry.url
            self.stack.setCurrentIndex(1)
            self.web_view.setUrl(QUrl(entry.url))
            self.state_changed.emit()

    # ------------------------------------------------------------------
    # Navigation Actions
    # ------------------------------------------------------------------
    def navigate_input(self, raw_input: str) -> None:
        cleaned = raw_input.strip()
        if not cleaned:
            self.show_home(record=True)
            return

        policy = self._policy_provider()
        safety = evaluate_safety(cleaned, policy)
        if safety.blocked:
            self.show_blocked(cleaned, safety.reason, safety.matched_rule, record=True)
            return

        target_url = build_navigation_target(cleaned, policy)
        self._mode = "web"
        self._display_address = target_url
        self._page_title = "Loading…"
        self._push_entry(_TabEntry(kind="web", url=target_url))
        self.stack.setCurrentIndex(1)
        self.web_view.setUrl(QUrl(target_url))
        self.state_changed.emit()

    def show_home(self, record: bool = True) -> None:
        self._replaying_history = False
        self._mode = "home"
        self._is_loading = False
        self._display_address = ""
        self._page_title = "Nibble Home"
        self.progress_bar.hide()
        self.web_view.stop()
        self.web_view.setUrl(QUrl("about:blank"))
        self.home_view.search_input.clear()
        self.stack.setCurrentIndex(0)
        if record:
            self._push_entry(_TabEntry(kind="home"))
        self.state_changed.emit()

    def show_blocked(self, attempted: str, reason: str, matched_rule: str, record: bool = True) -> None:
        self._replaying_history = False
        self._mode = "blocked"
        self._is_loading = False
        self._display_address = attempted
        self._page_title = "Blocked"
        self.progress_bar.hide()
        self.blocked_view.set_details(attempted, reason, matched_rule)
        self.stack.setCurrentIndex(2)
        if record:
            self._push_entry(
                _TabEntry(kind="blocked", query=attempted, reason=reason, rule=matched_rule)
            )
        self.state_changed.emit()

    def go_back(self) -> None:
        if self.can_go_back():
            self._index -= 1
            self._apply_entry(self._entries[self._index])

    def go_forward(self) -> None:
        if self.can_go_forward():
            self._index += 1
            self._apply_entry(self._entries[self._index])

    def reload_or_stop(self) -> None:
        if self._mode == "web" and self._is_loading:
            self.web_view.stop()
            return
        if self._mode == "home":
            return
        if self._mode == "blocked" and 0 <= self._index < len(self._entries):
            self.navigate_input(self._entries[self._index].query)
            return
        if self._display_address:
            # Re-verify current URL against latest policy before reloading
            policy = self._policy_provider()
            safety = evaluate_safety(self._display_address, policy)
            if safety.blocked:
                self.show_blocked(self._display_address, safety.reason, safety.matched_rule, record=True)
            else:
                self.web_view.reload()

    # ------------------------------------------------------------------
    # WebEngine Signal Handlers
    # ------------------------------------------------------------------
    def _on_navigation_blocked(self, url: str, reason: str, matched_rule: str) -> None:
        self.show_blocked(url, reason, matched_rule, record=True)

    def _on_url_changed(self, qurl: QUrl) -> None:
        url_str = qurl.toString()
        if not url_str or url_str in ("about:blank", "about:srcdoc"):
            return
        if self._mode != "web":
            return
        self._display_address = url_str
        if not self._replaying_history:
            self._push_entry(_TabEntry(kind="web", url=url_str))
        self.state_changed.emit()

    def _on_title_changed(self, title: str) -> None:
        if self._mode == "web" and title:
            self._page_title = title
            self.state_changed.emit()

    def _on_load_started(self) -> None:
        if self._mode == "web":
            self._is_loading = True
            self.progress_bar.setValue(10)
            self.progress_bar.show()
            self.state_changed.emit()

    def _on_load_progress(self, progress: int) -> None:
        if self._mode == "web":
            self.progress_bar.setValue(max(5, min(100, progress)))

    def _on_load_finished(self, _ok: bool) -> None:
        self._replaying_history = False
        self._is_loading = False
        self.progress_bar.hide()
        self.state_changed.emit()

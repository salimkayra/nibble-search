"""Main desktop browser window for Nibble Search."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QCloseEvent, QKeySequence, QShortcut
from PySide6.QtWebEngineCore import QWebEngineProfile
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from nibble_search import APP_NAME, APP_ORG
from nibble_search.agent_panel import CodingAgentPanel
from nibble_search.browser_engine import SafeWebPage, configure_safe_profile
from nibble_search.dialogs import AccountDialog, SettingsDialog
from nibble_search.safety import evaluate_safety
from nibble_search.storage import AppStore
from nibble_search.views import BrowserTab


def _repolish(widget: QWidget) -> None:
    style = widget.style()
    if style is not None:
        style.unpolish(widget)
        style.polish(widget)


class MainWindow(QMainWindow):
    """Top-level Nibble Search window with tabs, Safety Shield bar, and Coding Helper."""

    def __init__(
        self,
        store: AppStore,
        *,
        off_the_record: bool = False,
        verbose_js: bool = False,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._store = store
        self._verbose_js = verbose_js
        self.setWindowTitle(f"{APP_NAME} — {APP_ORG}")
        self.resize(1360, 840)

        # Standard Qt WebEngine profile (keeps full Chromium security & OS network settings)
        self._profile = (
            QWebEngineProfile(self)
            if off_the_record
            else QWebEngineProfile("NibbleSearch", self)
        )
        # Keep strong reference so Python GC never destroys the IO-thread interceptor
        self._interceptor = configure_safe_profile(
            self._profile,
            self._store.get_effective_policy,
        )

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_top_bar())

        # Horizontal splitter: Browser tabs (left) + Offline Coding Helper (right)
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        root.addWidget(self.splitter, 1)

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self._on_current_tab_changed)

        btn_new_tab = QPushButton("+")
        btn_new_tab.setObjectName("navBtn")
        btn_new_tab.setToolTip("New Tab (Ctrl+T)")
        btn_new_tab.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_new_tab.clicked.connect(lambda: self.add_tab(switch_to=True))
        self.tabs.setCornerWidget(btn_new_tab, Qt.Corner.TopRightCorner)
        self.splitter.addWidget(self.tabs)

        self.agent_panel = CodingAgentPanel(self._store.get_effective_policy)
        self.agent_panel.close_requested.connect(self.toggle_agent_panel)
        self.splitter.addWidget(self.agent_panel)
        self.splitter.setStretchFactor(0, 3)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setSizes([950, 410])

        self._install_shortcuts()
        self.add_tab(switch_to=True)
        self._refresh_header_and_tabs(recheck_open_pages=False)

        if self._store.recovered_from_corrupt:
            QMessageBox.information(
                self,
                "Settings Reset",
                "Your previous Nibble Search config file was unreadable and backed up as "
                f"{self._store.path}.corrupt. Default safety rules have been loaded.",
            )

    # ------------------------------------------------------------------
    # Top Navigation Chrome
    # ------------------------------------------------------------------
    def _build_top_bar(self) -> QWidget:
        bar = QWidget()
        bar.setObjectName("topBar")
        row = QHBoxLayout(bar)
        row.setContentsMargins(12, 8, 12, 8)
        row.setSpacing(8)

        # Navigation buttons
        self.btn_back = QPushButton("←")
        self.btn_back.setObjectName("navBtn")
        self.btn_back.setToolTip("Back (Alt+Left)")
        self.btn_back.setEnabled(False)
        self.btn_back.clicked.connect(self._go_back)

        self.btn_forward = QPushButton("→")
        self.btn_forward.setObjectName("navBtn")
        self.btn_forward.setToolTip("Forward (Alt+Right)")
        self.btn_forward.setEnabled(False)
        self.btn_forward.clicked.connect(self._go_forward)

        self.btn_reload = QPushButton("↻")
        self.btn_reload.setObjectName("navBtn")
        self.btn_reload.setToolTip("Reload / Stop (Ctrl+R)")
        self.btn_reload.clicked.connect(self._reload_or_stop)

        self.btn_home = QPushButton("⌂")
        self.btn_home.setObjectName("navBtn")
        self.btn_home.setToolTip("Home Dashboard")
        self.btn_home.clicked.connect(self._go_home)

        for btn in (self.btn_back, self.btn_forward, self.btn_reload, self.btn_home):
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            row.addWidget(btn)

        # Address / Search bar
        self.address_container = QFrame()
        self.address_container.setObjectName("addressContainer")
        self.address_container.setProperty("focused", False)
        addr_row = QHBoxLayout(self.address_container)
        addr_row.setContentsMargins(10, 2, 6, 2)
        addr_row.setSpacing(6)

        self.security_icon = QLabel("🛡")
        self.security_icon.setStyleSheet("color: #34d399; font-size: 13px; background: transparent;")
        addr_row.addWidget(self.security_icon)

        self.address_input = QLineEdit()
        self.address_input.setObjectName("addressInput")
        self.address_input.setPlaceholderText(
            "Nibble Search or enter a safe URL (e.g., w3schools.com)…"
        )
        self.address_input.returnPressed.connect(self._submit_address)
        self.address_input.textChanged.connect(self._on_address_text_changed)
        self.address_input.installEventFilter(self)
        addr_row.addWidget(self.address_input, 1)

        self.btn_clear_address = QPushButton("✕")
        self.btn_clear_address.setObjectName("navBtn")
        self.btn_clear_address.setFixedSize(24, 24)
        self.btn_clear_address.setToolTip("Clear address bar")
        self.btn_clear_address.hide()
        self.btn_clear_address.clicked.connect(self._clear_address)
        addr_row.addWidget(self.btn_clear_address)

        row.addWidget(self.address_container, 1)

        # Safety Shield badge
        self.shield_badge = QLabel("● Safety Shield Active")
        self.shield_badge.setObjectName("shieldBadgeActive")
        row.addWidget(self.shield_badge)

        # Toggle Coding Helper button
        self.btn_helper = QPushButton("</> Helper")
        self.btn_helper.setObjectName("skyBtn")
        self.btn_helper.setToolTip("Show or hide Offline Coding Helper (Ctrl+Shift+C)")
        self.btn_helper.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_helper.clicked.connect(self.toggle_agent_panel)
        row.addWidget(self.btn_helper)

        # Account button
        self.btn_account = QPushButton("Sign In")
        self.btn_account.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_account.clicked.connect(lambda: self.open_account_dialog())
        row.addWidget(self.btn_account)

        # Filter Settings button
        self.btn_settings = QPushButton("🔒 Filter Settings (0)")
        self.btn_settings.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_settings.clicked.connect(self.open_settings_dialog)
        row.addWidget(self.btn_settings)

        return bar

    def _install_shortcuts(self) -> None:
        bindings = (
            ("Ctrl+T", lambda: self.add_tab(switch_to=True)),
            ("Ctrl+W", lambda: self.close_tab(self.tabs.currentIndex())),
            ("Ctrl+L", self._focus_address_bar),
            ("Ctrl+R", self._reload_or_stop),
            ("F5", self._reload_or_stop),
            ("Alt+Left", self._go_back),
            ("Alt+Right", self._go_forward),
            ("Ctrl+Shift+C", self.toggle_agent_panel),
        )
        for keys, handler in bindings:
            shortcut = QShortcut(QKeySequence(keys), self)
            shortcut.activated.connect(handler)

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        if obj is self.address_input:
            if event.type() == QEvent.Type.FocusIn:
                self.address_container.setProperty("focused", True)
                _repolish(self.address_container)
                self.address_input.selectAll()
            elif event.type() == QEvent.Type.FocusOut:
                self.address_container.setProperty("focused", False)
                _repolish(self.address_container)
        return super().eventFilter(obj, event)

    # ------------------------------------------------------------------
    # Tab Management
    # ------------------------------------------------------------------
    def current_tab(self) -> Optional[BrowserTab]:
        widget = self.tabs.currentWidget()
        return widget if isinstance(widget, BrowserTab) else None

    def add_tab(self, *, switch_to: bool = True, start_in_web: bool = False) -> BrowserTab:
        tab = BrowserTab(
            profile=self._profile,
            policy_provider=self._store.get_effective_policy,
            new_tab_factory=self._create_popup_tab_page,
            start_in_web=start_in_web,
            verbose_js=self._verbose_js,
            parent=self.tabs,
        )
        policy = self._store.get_effective_policy()
        tab.refresh_policy_ui(policy.safe_bookmarks, self._store.is_admin_signed_in())
        tab.state_changed.connect(lambda t=tab: self._on_tab_state_changed(t))
        tab.manage_rules_requested.connect(self.open_settings_dialog)
        tab.open_coding_helper_requested.connect(self.show_agent_panel)

        idx = self.tabs.addTab(tab, tab.tab_title)
        if switch_to:
            self.tabs.setCurrentIndex(idx)
        return tab

    def _create_popup_tab_page(self, background: bool) -> Optional[SafeWebPage]:
        tab = self.add_tab(switch_to=not background, start_in_web=True)
        return tab.web_page

    def close_tab(self, index: int) -> None:
        if index < 0 or index >= self.tabs.count():
            return
        widget = self.tabs.widget(index)
        self.tabs.removeTab(index)
        if isinstance(widget, BrowserTab):
            widget.web_view.stop()
            widget.deleteLater()
        if self.tabs.count() == 0:
            self.add_tab(switch_to=True)

    def _on_tab_state_changed(self, tab: BrowserTab) -> None:
        idx = self.tabs.indexOf(tab)
        if idx >= 0:
            self.tabs.setTabText(idx, tab.tab_title)
            self.tabs.setTabToolTip(idx, tab.display_address or "Nibble Search Home")
        if tab is self.current_tab():
            self._sync_toolbar_to_tab(tab)

    def _on_current_tab_changed(self, _index: int) -> None:
        tab = self.current_tab()
        if tab is not None:
            self._sync_toolbar_to_tab(tab)

    def _sync_toolbar_to_tab(self, tab: BrowserTab) -> None:
        self.btn_back.setEnabled(tab.can_go_back())
        self.btn_forward.setEnabled(tab.can_go_forward())
        self.btn_reload.setText("✕" if tab.is_loading else "↻")

        if not self.address_input.hasFocus():
            self.address_input.blockSignals(True)
            self.address_input.setText(tab.display_address)
            self.address_input.blockSignals(False)
            self.btn_clear_address.setVisible(bool(tab.display_address))

        if tab.mode == "blocked":
            self.security_icon.setText("⊘")
            self.security_icon.setStyleSheet("color: #fb7185; font-size: 13px; background: transparent;")
        elif tab.mode == "web":
            is_https = tab.display_address.lower().startswith("https://")
            self.security_icon.setText("🔒" if is_https else "ⓘ")
            color = "#34d399" if is_https else "#fbbf24"
            self.security_icon.setStyleSheet(f"color: {color}; font-size: 12px; background: transparent;")
        else:
            self.security_icon.setText("🛡")
            self.security_icon.setStyleSheet("color: #34d399; font-size: 13px; background: transparent;")

    # ------------------------------------------------------------------
    # Toolbar & Sidebar Actions
    # ------------------------------------------------------------------
    def _focus_address_bar(self) -> None:
        self.address_input.setFocus()
        self.address_input.selectAll()

    def _on_address_text_changed(self, text: str) -> None:
        self.btn_clear_address.setVisible(bool(text))

    def _clear_address(self) -> None:
        self.address_input.clear()
        self.address_input.setFocus()

    def _submit_address(self) -> None:
        tab = self.current_tab()
        if tab is not None:
            raw = self.address_input.text()
            self.address_input.clearFocus()
            tab.navigate_input(raw)

    def _go_back(self) -> None:
        tab = self.current_tab()
        if tab is not None:
            tab.go_back()

    def _go_forward(self) -> None:
        tab = self.current_tab()
        if tab is not None:
            tab.go_forward()

    def _reload_or_stop(self) -> None:
        tab = self.current_tab()
        if tab is not None:
            tab.reload_or_stop()

    def _go_home(self) -> None:
        tab = self.current_tab()
        if tab is not None:
            tab.show_home(record=True)

    def show_agent_panel(self) -> None:
        if not self.agent_panel.isVisible():
            self.agent_panel.show()
            total = max(self.width(), 900)
            panel_w = min(430, max(360, total // 3))
            self.splitter.setSizes([total - panel_w, panel_w])
        self._update_helper_button_style()

    def toggle_agent_panel(self) -> None:
        if self.agent_panel.isVisible():
            self.agent_panel.hide()
        else:
            self.show_agent_panel()
        self._update_helper_button_style()

    def _update_helper_button_style(self) -> None:
        self.btn_helper.setObjectName("skyBtn" if self.agent_panel.isVisible() else "")
        _repolish(self.btn_helper)

    # ------------------------------------------------------------------
    # Account & Policy Dialogs
    # ------------------------------------------------------------------
    def open_account_dialog(self, info_message: str = "") -> None:
        dialog = AccountDialog(self._store, info_message=info_message, parent=self)
        dialog.session_changed.connect(
            lambda: self._refresh_header_and_tabs(recheck_open_pages=True)
        )
        dialog.open_settings_requested.connect(self.open_settings_dialog)
        dialog.exec()

    def open_settings_dialog(self) -> None:
        if not self._store.is_admin_signed_in():
            if not self._store.has_admin():
                msg = "Create your first Admin account to unlock Safety Filter Settings."
            else:
                msg = "Sign in with an Admin account to unlock Safety Filter Settings."
            self.open_account_dialog(info_message=msg)
            return

        dialog = SettingsDialog(self._store, parent=self)
        dialog.policy_changed.connect(
            lambda: self._refresh_header_and_tabs(recheck_open_pages=True)
        )
        dialog.exec()

    def _refresh_header_and_tabs(self, *, recheck_open_pages: bool) -> None:
        user = self._store.current_user
        is_admin = bool(user and user.is_admin)
        policy = self._store.get_effective_policy()

        if user is None:
            self.btn_account.setText("Set Up Admin" if not self._store.has_admin() else "Sign In")
        elif is_admin:
            self.btn_account.setText(f"★ {user.username} (Admin)")
        else:
            self.btn_account.setText(f"● {user.username}")

        rule_count = policy.active_rule_count()
        prefix = "" if is_admin else "🔒 "
        self.btn_settings.setText(f"{prefix}Filter Settings ({rule_count})")

        if not policy.master_shield:
            self.shield_badge.setObjectName("shieldBadgePaused")
            self.shield_badge.setText("● Safety Shield Paused")
        elif policy.allowlist_only:
            self.shield_badge.setObjectName("shieldBadgeAllowlist")
            self.shield_badge.setText("● Strict Allowlist Mode")
        else:
            self.shield_badge.setObjectName("shieldBadgeActive")
            self.shield_badge.setText("● Safety Shield Active")
        _repolish(self.shield_badge)

        for i in range(self.tabs.count()):
            widget = self.tabs.widget(i)
            if not isinstance(widget, BrowserTab):
                continue
            widget.refresh_policy_ui(policy.safe_bookmarks, is_admin)
            if recheck_open_pages and widget.mode == "web" and widget.display_address:
                res = evaluate_safety(widget.display_address, policy)
                if res.blocked:
                    widget.web_view.stop()
                    widget.show_blocked(
                        widget.display_address,
                        res.reason,
                        res.matched_rule,
                        record=True,
                    )

    # ------------------------------------------------------------------
    # Clean Shutdown
    # ------------------------------------------------------------------
    def closeEvent(self, event: QCloseEvent) -> None:
        if not self.agent_panel.confirm_discard_unsaved():
            event.ignore()
            return

        # Detach interceptor and stop/delete tabs before profile teardown
        self._profile.setUrlRequestInterceptor(None)
        while self.tabs.count() > 0:
            widget = self.tabs.widget(0)
            self.tabs.removeTab(0)
            if isinstance(widget, BrowserTab):
                widget.web_view.stop()
                widget.deleteLater()
        super().closeEvent(event)

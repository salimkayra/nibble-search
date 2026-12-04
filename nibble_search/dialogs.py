"""Account, first-run Admin setup, and Admin Safety Control Center dialogs."""

from __future__ import annotations

from typing import Callable, Optional, Sequence, Tuple

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from nibble_search.models import SCOPE_ALL, SCOPE_GUEST
from nibble_search.safety import extract_hostname, normalize_url
from nibble_search.storage import AppStore


class AccountDialog(QDialog):
    """Handles first-run Admin creation, Sign In, standard registration, and profile."""

    session_changed = Signal()
    open_settings_requested = Signal()

    def __init__(
        self,
        store: AppStore,
        info_message: str = "",
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._store = store
        self.setWindowTitle("Browser Account — Nibble Search")
        self.setMinimumWidth(430)
        self.setModal(True)

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 20)
        root.setSpacing(14)

        # Header
        hdr = QHBoxLayout()
        hdr.setSpacing(10)
        icon = QLabel("👤")
        icon.setFixedSize(36, 36)
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet(
            "background-color: rgba(14, 165, 233, 0.16);"
            "border: 1px solid rgba(14, 165, 233, 0.35);"
            "border-radius: 10px; font-size: 16px;"
        )
        hdr.addWidget(icon)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        self.hdr_title = QLabel("Browser Account")
        self.hdr_title.setStyleSheet("font-size: 16px; font-weight: 700; color: #ffffff;")
        self.hdr_sub = QLabel("Sign in to access personalized or admin controls")
        self.hdr_sub.setStyleSheet("font-size: 12px; color: #94a3b8;")
        title_col.addWidget(self.hdr_title)
        title_col.addWidget(self.hdr_sub)
        hdr.addLayout(title_col, 1)
        root.addLayout(hdr)

        # Alert banner
        self.alert_label = QLabel("")
        self.alert_label.setWordWrap(True)
        self.alert_label.hide()
        root.addWidget(self.alert_label)

        # Stacked views: 0=Admin Setup, 1=Auth (Sign In/Register), 2=Profile
        self.stack = QStackedWidget()
        root.addWidget(self.stack)

        self._build_admin_setup_view()
        self._build_auth_view()
        self._build_profile_view()

        close_row = QHBoxLayout()
        close_row.addStretch(1)
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        close_row.addWidget(close_btn)
        root.addLayout(close_row)

        self._refresh_view()
        if info_message:
            self._show_alert(info_message, "info")

    def _show_alert(self, message: str, kind: str = "error") -> None:
        palette = {
            "error": ("rgba(244, 63, 94, 0.12)", "rgba(244, 63, 94, 0.4)", "#fda4af"),
            "success": ("rgba(16, 185, 129, 0.12)", "rgba(16, 185, 129, 0.4)", "#6ee7b7"),
            "info": ("rgba(245, 158, 11, 0.12)", "rgba(245, 158, 11, 0.4)", "#fcd34d"),
        }
        bg, border, fg = palette.get(kind, palette["error"])
        self.alert_label.setStyleSheet(
            f"background-color: {bg}; border: 1px solid {border}; color: {fg};"
            "border-radius: 10px; padding: 8px 12px; font-size: 12px;"
        )
        self.alert_label.setText(message)
        self.alert_label.show()

    def _hide_alert(self) -> None:
        self.alert_label.hide()

    # ------------------------------------------------------------------
    # View 0: First-Run Admin Setup (no hardcoded password!)
    # ------------------------------------------------------------------
    def _build_admin_setup_view(self) -> None:
        page = QWidget()
        col = QVBoxLayout(page)
        col.setContentsMargins(0, 4, 0, 4)
        col.setSpacing(10)

        note = QLabel(
            "Create the initial <b>Admin</b> account to protect Safety Shield settings. "
            "Passwords are stored locally using salted PBKDF2-SHA256 hashing."
        )
        note.setWordWrap(True)
        note.setStyleSheet("font-size: 12px; color: #cbd5e1;")
        col.addWidget(note)

        self.setup_user = QLineEdit()
        self.setup_user.setPlaceholderText("Admin username (e.g., parent_admin)")
        col.addWidget(QLabel("Admin Username"))
        col.addWidget(self.setup_user)

        self.setup_pass = QLineEdit()
        self.setup_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.setup_pass.setPlaceholderText("At least 6 characters")
        col.addWidget(QLabel("Admin Password"))
        col.addWidget(self.setup_pass)

        self.setup_confirm = QLineEdit()
        self.setup_confirm.setEchoMode(QLineEdit.EchoMode.Password)
        self.setup_confirm.setPlaceholderText("Re-enter password")
        self.setup_confirm.returnPressed.connect(self._handle_create_admin)
        col.addWidget(QLabel("Confirm Password"))
        col.addWidget(self.setup_confirm)

        btn = QPushButton("Create Admin Account")
        btn.setObjectName("amberBtn")
        btn.clicked.connect(self._handle_create_admin)
        col.addSpacing(4)
        col.addWidget(btn)
        col.addStretch(1)

        self.stack.addWidget(page)

    # ------------------------------------------------------------------
    # View 1: Sign In / Register Standard Account
    # ------------------------------------------------------------------
    def _build_auth_view(self) -> None:
        self.auth_tabs = QTabWidget()

        # Sign In tab
        signin = QWidget()
        scol = QVBoxLayout(signin)
        scol.setContentsMargins(0, 12, 0, 4)
        scol.setSpacing(9)

        self.login_user = QLineEdit()
        self.login_user.setPlaceholderText("Enter username")
        scol.addWidget(QLabel("Username"))
        scol.addWidget(self.login_user)

        self.login_pass = QLineEdit()
        self.login_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.login_pass.setPlaceholderText("Enter password")
        self.login_pass.returnPressed.connect(self._handle_sign_in)
        scol.addWidget(QLabel("Password"))
        scol.addWidget(self.login_pass)

        btn_in = QPushButton("Sign In")
        btn_in.setObjectName("skyBtn")
        btn_in.clicked.connect(self._handle_sign_in)
        scol.addSpacing(4)
        scol.addWidget(btn_in)
        scol.addStretch(1)
        self.auth_tabs.addTab(signin, "Sign In")

        # Register tab
        reg = QWidget()
        rcol = QVBoxLayout(reg)
        rcol.setContentsMargins(0, 12, 0, 4)
        rcol.setSpacing(9)

        self.reg_user = QLineEdit()
        self.reg_user.setPlaceholderText("e.g., student_coder")
        rcol.addWidget(QLabel("Choose Username"))
        rcol.addWidget(self.reg_user)

        self.reg_pass = QLineEdit()
        self.reg_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.reg_pass.setPlaceholderText("At least 4 characters")
        self.reg_pass.returnPressed.connect(self._handle_register)
        rcol.addWidget(QLabel("Choose Password"))
        rcol.addWidget(self.reg_pass)

        hint = QLabel(
            "Standard accounts browse safely with per-account rules. "
            "Only an Admin account can modify Safety Shield settings."
        )
        hint.setWordWrap(True)
        hint.setStyleSheet("font-size: 11px; color: #94a3b8;")
        rcol.addWidget(hint)

        btn_reg = QPushButton("Create Standard Account")
        btn_reg.setObjectName("primaryBtn")
        btn_reg.clicked.connect(self._handle_register)
        rcol.addWidget(btn_reg)
        rcol.addStretch(1)
        self.auth_tabs.addTab(reg, "Create Account")

        self.auth_tabs.currentChanged.connect(lambda _i: self._hide_alert())
        self.stack.addWidget(self.auth_tabs)

    # ------------------------------------------------------------------
    # View 2: Signed-In Profile
    # ------------------------------------------------------------------
    def _build_profile_view(self) -> None:
        page = QWidget()
        col = QVBoxLayout(page)
        col.setContentsMargins(0, 4, 0, 4)
        col.setSpacing(12)

        card = QFrame()
        card.setObjectName("profileCard")
        crow = QHBoxLayout(card)
        crow.setContentsMargins(14, 14, 14, 14)
        crow.setSpacing(12)

        self.avatar_lbl = QLabel("U")
        self.avatar_lbl.setFixedSize(48, 48)
        self.avatar_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        crow.addWidget(self.avatar_lbl)

        info_col = QVBoxLayout()
        info_col.setSpacing(3)
        name_row = QHBoxLayout()
        self.prof_name = QLabel("")
        self.prof_name.setStyleSheet("font-size: 16px; font-weight: 700; color: #ffffff; background: transparent;")
        self.prof_role = QLabel("")
        name_row.addWidget(self.prof_name)
        name_row.addWidget(self.prof_role)
        name_row.addStretch(1)
        info_col.addLayout(name_row)

        self.prof_desc = QLabel("")
        self.prof_desc.setStyleSheet("font-size: 12px; color: #94a3b8; background: transparent;")
        info_col.addWidget(self.prof_desc)
        crow.addLayout(info_col, 1)
        col.addWidget(card)

        # Admin quick box
        self.admin_box = QFrame()
        self.admin_box.setObjectName("adminBox")
        acol = QVBoxLayout(self.admin_box)
        acol.setContentsMargins(14, 12, 14, 12)
        acol.setSpacing(8)
        atitle = QLabel("★ Administrator Privileges Active")
        atitle.setStyleSheet("font-size: 12px; font-weight: 700; color: #fcd34d; background: transparent;")
        adesc = QLabel(
            "You can manage global and per-account blocked domains, keywords, "
            "SafeSearch enforcement, and approved bookmarks."
        )
        adesc.setWordWrap(True)
        adesc.setStyleSheet("font-size: 12px; color: #cbd5e1; background: transparent;")
        open_btn = QPushButton("Open Safety Filter Settings")
        open_btn.setObjectName("amberBtn")
        open_btn.clicked.connect(self._open_settings)
        acol.addWidget(atitle)
        acol.addWidget(adesc)
        acol.addWidget(open_btn)
        col.addWidget(self.admin_box)

        # Change password section
        pwd_box = QFrame()
        pwd_box.setObjectName("ruleBox")
        pcol = QVBoxLayout(pwd_box)
        pcol.setContentsMargins(12, 10, 12, 10)
        pcol.setSpacing(7)
        ptitle = QLabel("CHANGE PASSWORD")
        ptitle.setObjectName("sectionLabel")
        pcol.addWidget(ptitle)

        self.cur_pass = QLineEdit()
        self.cur_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.cur_pass.setPlaceholderText("Current password")
        pcol.addWidget(self.cur_pass)

        self.new_pass = QLineEdit()
        self.new_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.new_pass.setPlaceholderText("New password")
        self.new_pass.returnPressed.connect(self._handle_change_password)
        pcol.addWidget(self.new_pass)

        btn_pwd = QPushButton("Update Password")
        btn_pwd.clicked.connect(self._handle_change_password)
        pcol.addWidget(btn_pwd)
        col.addWidget(pwd_box)

        btn_out = QPushButton("Sign Out")
        btn_out.setObjectName("dangerBtn")
        btn_out.clicked.connect(self._handle_sign_out)
        col.addWidget(btn_out)
        col.addStretch(1)

        self.stack.addWidget(page)

    def _refresh_view(self) -> None:
        user = self._store.current_user
        if user is not None:
            self.hdr_title.setText("Account Profile")
            self.hdr_sub.setText(f"Signed in as {user.username}")
            self.avatar_lbl.setText(user.username[0].upper())
            self.prof_name.setText(user.username)
            if user.is_admin:
                self.avatar_lbl.setStyleSheet(
                    "background-color: #d97706; color: #ffffff; border-radius: 12px;"
                    "font-size: 20px; font-weight: 800;"
                )
                self.prof_role.setText("ADMIN")
                self.prof_role.setStyleSheet(
                    "background-color: rgba(245, 158, 11, 0.2); color: #fcd34d;"
                    "border: 1px solid rgba(245, 158, 11, 0.4); border-radius: 8px;"
                    "padding: 2px 7px; font-size: 10px; font-weight: 700;"
                )
                self.prof_desc.setText("Full Safety Shield & Filter Management Access")
                self.admin_box.show()
            else:
                self.avatar_lbl.setStyleSheet(
                    "background-color: #0284c7; color: #ffffff; border-radius: 12px;"
                    "font-size: 20px; font-weight: 800;"
                )
                self.prof_role.setText("STANDARD")
                self.prof_role.setStyleSheet(
                    "background-color: rgba(14, 165, 233, 0.2); color: #7dd3fc;"
                    "border: 1px solid rgba(14, 165, 233, 0.4); border-radius: 8px;"
                    "padding: 2px 7px; font-size: 10px; font-weight: 700;"
                )
                self.prof_desc.setText("Protected Safe Browsing Mode")
                self.admin_box.hide()
            self.stack.setCurrentIndex(2)
        elif not self._store.has_admin():
            self.hdr_title.setText("First-Time Admin Setup")
            self.hdr_sub.setText("Create a parent or teacher admin account")
            self.stack.setCurrentIndex(0)
        else:
            self.hdr_title.setText("Browser Account")
            self.hdr_sub.setText("Sign in or create a standard user account")
            self.stack.setCurrentIndex(1)

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    def _handle_create_admin(self) -> None:
        uname = self.setup_user.text().strip()
        pwd = self.setup_pass.text()
        confirm = self.setup_confirm.text()
        if pwd != confirm:
            self._show_alert("Passwords do not match.", "error")
            return
        try:
            session = self._store.create_admin(uname, pwd, sign_in=True)
        except ValueError as exc:
            self._show_alert(str(exc), "error")
            return
        self.setup_user.clear()
        self.setup_pass.clear()
        self.setup_confirm.clear()
        self._refresh_view()
        self._show_alert(f"Admin account '{session.username}' created and signed in!", "success")
        self.session_changed.emit()

    def _handle_sign_in(self) -> None:
        uname = self.login_user.text().strip()
        pwd = self.login_pass.text()
        session = self._store.authenticate(uname, pwd)
        if session is None:
            self._show_alert("Invalid username or password. Please try again.", "error")
            return
        self.login_user.clear()
        self.login_pass.clear()
        self._refresh_view()
        self._show_alert(f"Welcome back, {session.username}!", "success")
        self.session_changed.emit()

    def _handle_register(self) -> None:
        uname = self.reg_user.text().strip()
        pwd = self.reg_pass.text()
        try:
            session = self._store.register_user(uname, pwd, sign_in=True)
        except ValueError as exc:
            self._show_alert(str(exc), "error")
            return
        self.reg_user.clear()
        self.reg_pass.clear()
        self._refresh_view()
        self._show_alert(f"Account created! Signed in as {session.username}.", "success")
        self.session_changed.emit()

    def _handle_change_password(self) -> None:
        user = self._store.current_user
        if user is None:
            return
        try:
            self._store.change_password(user.username, self.cur_pass.text(), self.new_pass.text())
        except ValueError as exc:
            self._show_alert(str(exc), "error")
            return
        self.cur_pass.clear()
        self.new_pass.clear()
        self._show_alert("Password updated and saved securely.", "success")

    def _handle_sign_out(self) -> None:
        self._store.sign_out()
        self.cur_pass.clear()
        self.new_pass.clear()
        self._refresh_view()
        self._show_alert("You have been signed out.", "info")
        self.session_changed.emit()

    def _open_settings(self) -> None:
        self.accept()
        self.open_settings_requested.emit()


def _populate_chip_grid(
    grid: QGridLayout,
    items: Sequence[Tuple[str, Callable[[], None]]],
    empty_text: str,
    object_name: str = "chipBtn",
    columns: int = 3,
) -> None:
    while grid.count():
        old = grid.takeAt(0)
        w = old.widget()
        if w is not None:
            w.deleteLater()

    if not items:
        lbl = QLabel(empty_text)
        lbl.setStyleSheet("color: #64748b; font-size: 12px; font-style: italic; background: transparent;")
        grid.addWidget(lbl, 0, 0, 1, columns)
        return

    for idx, (label, on_remove) in enumerate(items):
        btn = QPushButton(f"{label}  ✕")
        btn.setObjectName(object_name)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setToolTip("Click to remove")
        btn.clicked.connect(lambda _c=False, fn=on_remove: fn())
        grid.addWidget(btn, idx // columns, idx % columns)


class SettingsDialog(QDialog):
    """Admin Safety Control Center for global and per-account filtering policies."""

    policy_changed = Signal()

    def __init__(self, store: AppStore, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._store = store
        self._selected_scope: str = SCOPE_ALL

        self.setWindowTitle("Admin Safety Control Center — Nibble Search")
        self.resize(720, 680)
        self.setModal(True)

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(12)

        # Header
        hdr = QVBoxLayout()
        hdr.setSpacing(2)
        title = QLabel("🛡 Admin Safety Control Center")
        title.setStyleSheet("font-size: 17px; font-weight: 800; color: #ffffff;")
        sub = QLabel("Configure global or per-account safety shields, filters, SafeSearch, and bookmarks")
        sub.setStyleSheet("font-size: 12px; color: #94a3b8;")
        hdr.addWidget(title)
        hdr.addWidget(sub)
        root.addLayout(hdr)

        # Scrollable body
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        root.addWidget(scroll, 1)

        body = QWidget()
        bcol = QVBoxLayout(body)
        bcol.setContentsMargins(0, 4, 8, 4)
        bcol.setSpacing(16)
        scroll.setWidget(body)

        # Scope selector card
        scope_card = QFrame()
        scope_card.setObjectName("scopeCard")
        sc_col = QVBoxLayout(scope_card)
        sc_col.setContentsMargins(14, 12, 14, 12)
        sc_col.setSpacing(8)

        sc_row = QHBoxLayout()
        sc_text = QVBoxLayout()
        sc_lbl = QLabel("TARGET ACCOUNT SCOPE")
        sc_lbl.setStyleSheet("font-size: 11px; font-weight: 700; color: #38bdf8; background: transparent;")
        self.scope_desc = QLabel("")
        self.scope_desc.setWordWrap(True)
        self.scope_desc.setStyleSheet("font-size: 11px; color: #94a3b8; background: transparent;")
        sc_text.addWidget(sc_lbl)
        sc_text.addWidget(self.scope_desc)
        sc_row.addLayout(sc_text, 1)

        self.scope_combo = QComboBox()
        self.scope_combo.setMinimumWidth(220)
        self.scope_combo.currentIndexChanged.connect(self._on_scope_changed)
        sc_row.addWidget(self.scope_combo)
        sc_col.addLayout(sc_row)

        self.override_banner = QFrame()
        self.override_banner.setObjectName("overrideBanner")
        ob_row = QHBoxLayout(self.override_banner)
        ob_row.setContentsMargins(10, 6, 10, 6)
        ob_lbl = QLabel("★ Custom per-account policy is active for this scope.")
        ob_lbl.setStyleSheet("font-size: 11px; color: #7dd3fc; background: transparent;")
        reset_btn = QPushButton("Reset to Global")
        reset_btn.setObjectName("dangerBtn")
        reset_btn.clicked.connect(self._reset_scope)
        ob_row.addWidget(ob_lbl, 1)
        ob_row.addWidget(reset_btn)
        self.override_banner.hide()
        sc_col.addWidget(self.override_banner)
        bcol.addWidget(scope_card)

        # Feature switches
        self.switches_hdr = QLabel("SAFETY SHIELD CONTROLS")
        self.switches_hdr.setObjectName("sectionLabel")
        bcol.addWidget(self.switches_hdr)

        sw_grid = QGridLayout()
        sw_grid.setSpacing(10)
        self.chk_master = self._make_toggle_card(
            "Master Safety Shield",
            "Enable or pause all browser filters",
            "master_shield",
        )
        self.chk_safesearch = self._make_toggle_card(
            "SafeSearch Enforcement",
            "Force strict SafeSearch on Google, DuckDuckGo & Bing",
            "safe_search",
        )
        self.chk_domain = self._make_toggle_card(
            "Domain Blocker",
            "Block top-level sites and sub-resources on restricted list",
            "domain_filter",
        )
        self.chk_keyword = self._make_toggle_card(
            "Keyword / Bad-Word Filter",
            "Scan URLs, searches, and Coding Helper prompts",
            "keyword_filter",
        )
        self.chk_allowlist = self._make_toggle_card(
            "Strict Allowlist-Only Mode",
            "Only allow navigation to approved domains in Safe Bookmarks below",
            "allowlist_only",
        )
        sw_grid.addWidget(self.chk_master[0], 0, 0)
        sw_grid.addWidget(self.chk_safesearch[0], 0, 1)
        sw_grid.addWidget(self.chk_domain[0], 1, 0)
        sw_grid.addWidget(self.chk_keyword[0], 1, 1)
        sw_grid.addWidget(self.chk_allowlist[0], 2, 0, 1, 2)
        bcol.addLayout(sw_grid)

        # Blocked Domains
        dom_hdr = QHBoxLayout()
        self.dom_count_lbl = QLabel("BLOCKED DOMAINS (0)")
        self.dom_count_lbl.setObjectName("sectionLabel")
        btn_clear_dom = QPushButton("Clear All")
        btn_clear_dom.setObjectName("dangerBtn")
        btn_clear_dom.clicked.connect(self._clear_domains)
        dom_hdr.addWidget(self.dom_count_lbl)
        dom_hdr.addStretch(1)
        dom_hdr.addWidget(btn_clear_dom)
        bcol.addLayout(dom_hdr)

        dom_form = QHBoxLayout()
        self.input_domain = QLineEdit()
        self.input_domain.setPlaceholderText("e.g., example-bad-site.com")
        self.input_domain.returnPressed.connect(self._add_domain)
        btn_add_dom = QPushButton("Block Domain")
        btn_add_dom.setObjectName("primaryBtn")
        btn_add_dom.clicked.connect(self._add_domain)
        dom_form.addWidget(self.input_domain, 1)
        dom_form.addWidget(btn_add_dom)
        bcol.addLayout(dom_form)

        dom_box = QFrame()
        dom_box.setObjectName("ruleBox")
        self.dom_grid = QGridLayout(dom_box)
        self.dom_grid.setContentsMargins(10, 10, 10, 10)
        self.dom_grid.setSpacing(6)
        bcol.addWidget(dom_box)

        # Blocked Keywords
        kw_hdr = QHBoxLayout()
        self.kw_count_lbl = QLabel("BLOCKED KEYWORDS / BAD WORDS (0)")
        self.kw_count_lbl.setObjectName("sectionLabel")
        btn_clear_kw = QPushButton("Clear All")
        btn_clear_kw.setObjectName("dangerBtn")
        btn_clear_kw.clicked.connect(self._clear_keywords)
        kw_hdr.addWidget(self.kw_count_lbl)
        kw_hdr.addStretch(1)
        kw_hdr.addWidget(btn_clear_kw)
        bcol.addLayout(kw_hdr)

        kw_form = QHBoxLayout()
        self.input_keyword = QLineEdit()
        self.input_keyword.setPlaceholderText("Add a blocked word or phrase…")
        self.input_keyword.returnPressed.connect(self._add_keyword)
        btn_add_kw = QPushButton("Block Word")
        btn_add_kw.setObjectName("primaryBtn")
        btn_add_kw.clicked.connect(self._add_keyword)
        kw_form.addWidget(self.input_keyword, 1)
        kw_form.addWidget(btn_add_kw)
        bcol.addLayout(kw_form)

        kw_box = QFrame()
        kw_box.setObjectName("ruleBox")
        self.kw_grid = QGridLayout(kw_box)
        self.kw_grid.setContentsMargins(10, 10, 10, 10)
        self.kw_grid.setSpacing(6)
        bcol.addWidget(kw_box)

        # Approved Safe Bookmarks / Allowlist
        self.bm_count_lbl = QLabel("APPROVED SAFE BOOKMARKS / ALLOWLIST (0)")
        self.bm_count_lbl.setObjectName("sectionLabel")
        bcol.addWidget(self.bm_count_lbl)

        bm_form = QHBoxLayout()
        self.input_bm_title = QLineEdit()
        self.input_bm_title.setPlaceholderText("Site Title (e.g., Code.org)")
        self.input_bm_url = QLineEdit()
        self.input_bm_url.setPlaceholderText("URL (e.g., code.org)")
        self.input_bm_url.returnPressed.connect(self._add_bookmark)
        btn_add_bm = QPushButton("Add Safe Site")
        btn_add_bm.setObjectName("skyBtn")
        btn_add_bm.clicked.connect(self._add_bookmark)
        bm_form.addWidget(self.input_bm_title, 1)
        bm_form.addWidget(self.input_bm_url, 1)
        bm_form.addWidget(btn_add_bm)
        bcol.addLayout(bm_form)

        bm_box = QFrame()
        bm_box.setObjectName("ruleBox")
        self.bm_grid = QGridLayout(bm_box)
        self.bm_grid.setContentsMargins(10, 10, 10, 10)
        self.bm_grid.setSpacing(6)
        bcol.addWidget(bm_box)
        bcol.addStretch(1)

        # Footer
        footer = QHBoxLayout()
        saved_lbl = QLabel(f"Saved automatically to {self._store.path}")
        saved_lbl.setStyleSheet("font-size: 11px; color: #64748b;")
        done_btn = QPushButton("Done")
        done_btn.setObjectName("primaryBtn")
        done_btn.clicked.connect(self.accept)
        footer.addWidget(saved_lbl, 1)
        footer.addWidget(done_btn)
        root.addLayout(footer)

        self._populate_scope_combo()
        self._sync_ui()

    def _make_toggle_card(self, title: str, desc: str, flag_name: str) -> Tuple[QFrame, QCheckBox]:
        frame = QFrame()
        frame.setObjectName("ruleBox")
        col = QVBoxLayout(frame)
        col.setContentsMargins(12, 10, 12, 10)
        col.setSpacing(3)
        chk = QCheckBox(title)
        chk.toggled.connect(lambda checked, f=flag_name: self._on_flag_toggled(f, checked))
        lbl = QLabel(desc)
        lbl.setWordWrap(True)
        lbl.setStyleSheet("font-size: 11px; color: #94a3b8; padding-left: 26px; background: transparent;")
        col.addWidget(chk)
        col.addWidget(lbl)
        return frame, chk

    def _populate_scope_combo(self) -> None:
        self.scope_combo.blockSignals(True)
        self.scope_combo.clear()
        self.scope_combo.addItem("All Accounts (Global Default)", SCOPE_ALL)
        guest_star = " ★ Custom" if self._store.has_custom_policy(SCOPE_GUEST) else ""
        self.scope_combo.addItem(f"Guest (Signed-Out Users){guest_star}", SCOPE_GUEST)
        for acc in self._store.list_accounts():
            star = " ★ Custom" if self._store.has_custom_policy(acc.username) else ""
            prefix = "★" if acc.is_admin else "•"
            self.scope_combo.addItem(f"{prefix} {acc.username} ({acc.role}){star}", acc.username)

        match_idx = 0
        for i in range(self.scope_combo.count()):
            if self.scope_combo.itemData(i) == self._selected_scope:
                match_idx = i
                break
        self.scope_combo.setCurrentIndex(match_idx)
        self._selected_scope = str(self.scope_combo.itemData(match_idx))
        self.scope_combo.blockSignals(False)

    def _sync_ui(self) -> None:
        policy = self._store.get_policy_for_scope(self._selected_scope)

        for chk, val in (
            (self.chk_master[1], policy.master_shield),
            (self.chk_safesearch[1], policy.safe_search),
            (self.chk_domain[1], policy.domain_filter),
            (self.chk_keyword[1], policy.keyword_filter),
            (self.chk_allowlist[1], policy.allowlist_only),
        ):
            chk.blockSignals(True)
            chk.setChecked(val)
            chk.blockSignals(False)

        if self._selected_scope == SCOPE_ALL:
            self.switches_hdr.setText("SAFETY SHIELD CONTROLS (ALL ACCOUNTS — GLOBAL)")
            self.scope_desc.setText(
                "Editing default global safety rules applied to all accounts unless overridden."
            )
            self.override_banner.hide()
        else:
            label = "Guest Users" if self._selected_scope == SCOPE_GUEST else self._selected_scope
            has_custom = self._store.has_custom_policy(self._selected_scope)
            self.switches_hdr.setText(f"SAFETY SHIELD CONTROLS ({label.upper()})")
            self.scope_desc.setText(
                f"Custom rules active specifically for {label}."
                if has_custom
                else f"Inheriting Global Default rules. Any change below creates a custom policy for {label}."
            )
            self.override_banner.setVisible(has_custom)

        self.dom_count_lbl.setText(f"BLOCKED DOMAINS ({len(policy.blocked_domains)})")
        _populate_chip_grid(
            self.dom_grid,
            [(d, lambda dom=d: self._remove_domain(dom)) for d in policy.blocked_domains],
            "No blocked domains configured.",
            object_name="chipBtn",
            columns=3,
        )

        self.kw_count_lbl.setText(f"BLOCKED KEYWORDS / BAD WORDS ({len(policy.blocked_keywords)})")
        _populate_chip_grid(
            self.kw_grid,
            [(k, lambda kw=k: self._remove_keyword(kw)) for k in policy.blocked_keywords],
            "No blocked keywords configured.",
            object_name="chipBtn",
            columns=4,
        )

        self.bm_count_lbl.setText(f"APPROVED SAFE BOOKMARKS / ALLOWLIST ({len(policy.safe_bookmarks)})")
        bm_items = []
        for idx, bm in enumerate(policy.safe_bookmarks):
            host = extract_hostname(normalize_url(bm.url)) or bm.url
            bm_items.append((f"{bm.title} ({host})", lambda i=idx: self._remove_bookmark(i)))
        _populate_chip_grid(
            self.bm_grid,
            bm_items,
            "No safe bookmarks configured.",
            object_name="bookmarkChip",
            columns=2,
        )

    def _after_mutation(self) -> None:
        self._populate_scope_combo()
        self._sync_ui()
        self.policy_changed.emit()

    def _on_scope_changed(self, idx: int) -> None:
        data = self.scope_combo.itemData(idx)
        if data:
            self._selected_scope = str(data)
            self._sync_ui()

    def _on_flag_toggled(self, flag_name: str, checked: bool) -> None:
        self._store.set_policy_flag(self._selected_scope, flag_name, checked)
        self._after_mutation()

    def _reset_scope(self) -> None:
        self._store.reset_account_policy(self._selected_scope)
        self._after_mutation()

    def _add_domain(self) -> None:
        if self._store.add_blocked_domain(self._selected_scope, self.input_domain.text()):
            self._after_mutation()
        self.input_domain.clear()

    def _remove_domain(self, domain: str) -> None:
        self._store.remove_blocked_domain(self._selected_scope, domain)
        self._after_mutation()

    def _clear_domains(self) -> None:
        self._store.clear_blocked_domains(self._selected_scope)
        self._after_mutation()

    def _add_keyword(self) -> None:
        if self._store.add_blocked_keyword(self._selected_scope, self.input_keyword.text()):
            self._after_mutation()
        self.input_keyword.clear()

    def _remove_keyword(self, keyword: str) -> None:
        self._store.remove_blocked_keyword(self._selected_scope, keyword)
        self._after_mutation()

    def _clear_keywords(self) -> None:
        self._store.clear_blocked_keywords(self._selected_scope)
        self._after_mutation()

    def _add_bookmark(self) -> None:
        added = self._store.add_bookmark(
            self._selected_scope,
            self.input_bm_title.text(),
            self.input_bm_url.text(),
        )
        if added:
            self.input_bm_title.clear()
            self.input_bm_url.clear()
            self._after_mutation()

    def _remove_bookmark(self, index: int) -> None:
        self._store.remove_bookmark(self._selected_scope, index)
        self._after_mutation()

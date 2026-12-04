"""Collapsible Offline Coding Helper & approval-gated Project Folder Editor."""

from __future__ import annotations

import html
import re
from pathlib import Path
from typing import Callable, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFontMetricsF, QSyntaxHighlighter, QTextCharFormat, QTextDocument
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QTabWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from nibble_search.coding_agent import OfflineCodingAgent, ProposedEdit
from nibble_search.models import SafetyPolicy
from nibble_search.workspace import ALLOWED_EXTENSIONS, ProjectWorkspace, WorkspaceError

PolicyProvider = Callable[[], SafetyPolicy]

_BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
_ITALIC_RE = re.compile(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)")
_INLINE_CODE_RE = re.compile(r"`([^`]+)`")


def _render_safe_markdown(text: str) -> str:
    """Escape raw text and convert basic inline markdown (**bold**, *italic*, `code`)."""
    escaped = html.escape(text)
    escaped = _INLINE_CODE_RE.sub(
        r'<code style="background:#1e293b;color:#6ee7b7;padding:1px 4px;'
        r'border-radius:4px;font-family:monospace;">\1</code>',
        escaped,
    )
    escaped = _BOLD_RE.sub(r"<b>\1</b>", escaped)
    escaped = _ITALIC_RE.sub(r"<i>\1</i>", escaped)
    return escaped.replace("\n", "<br>")


class _DiffHighlighter(QSyntaxHighlighter):
    """Highlights unified diff additions, removals, and hunk headers."""

    def __init__(self, doc: QTextDocument) -> None:
        super().__init__(doc)
        self._add_fmt = QTextCharFormat()
        self._add_fmt.setForeground(QColor("#34d399"))
        self._add_fmt.setBackground(QColor(16, 185, 129, 28))

        self._del_fmt = QTextCharFormat()
        self._del_fmt.setForeground(QColor("#fb7185"))
        self._del_fmt.setBackground(QColor(244, 63, 94, 28))

        self._hdr_fmt = QTextCharFormat()
        self._hdr_fmt.setForeground(QColor("#38bdf8"))

        self._meta_fmt = QTextCharFormat()
        self._meta_fmt.setForeground(QColor("#94a3b8"))

    def highlightBlock(self, text: str) -> None:
        if text.startswith("+++") or text.startswith("---"):
            self.setFormat(0, len(text), self._meta_fmt)
        elif text.startswith("@@"):
            self.setFormat(0, len(text), self._hdr_fmt)
        elif text.startswith("+"):
            self.setFormat(0, len(text), self._add_fmt)
        elif text.startswith("-"):
            self.setFormat(0, len(text), self._del_fmt)


class DiffConfirmDialog(QDialog):
    """Explicit save confirmation dialog showing a unified diff preview."""

    def __init__(
        self,
        rel_path: str,
        summary: str,
        diff_text: str,
        is_new_file: bool,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Confirm File Create" if is_new_file else "Confirm File Save")
        self.resize(680, 460)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        action_word = "Create new file" if is_new_file else "Save changes to"
        title = QLabel(f"{action_word}: {rel_path}")
        title.setStyleSheet("font-size: 15px; font-weight: 700; color: #ffffff;")
        layout.addWidget(title)

        sub = QLabel(summary)
        sub.setWordWrap(True)
        sub.setStyleSheet("font-size: 12px; color: #94a3b8;")
        layout.addWidget(sub)

        diff_view = QPlainTextEdit()
        diff_view.setObjectName("diffViewer")
        diff_view.setReadOnly(True)
        diff_view.setPlainText(diff_text or "(Empty new file)")
        self._highlighter = _DiffHighlighter(diff_view.document())
        layout.addWidget(diff_view, 1)

        note = QLabel("Nothing is written to disk until you click Approve & Save.")
        note.setStyleSheet("font-size: 11px; color: #64748b;")
        layout.addWidget(note)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)

        approve_btn = QPushButton("Approve & Save")
        approve_btn.setObjectName("primaryBtn")
        approve_btn.clicked.connect(self.accept)
        btn_row.addWidget(approve_btn)
        layout.addLayout(btn_row)


class CodingAgentPanel(QWidget):
    """Right-hand dock panel containing the Offline Tutor Chat and Project Editor."""

    close_requested = Signal()

    def __init__(
        self,
        policy_provider: PolicyProvider,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("agentPanel")
        self.setMinimumWidth(340)

        self._policy_provider = policy_provider
        self._agent = OfflineCodingAgent()
        self._workspace: Optional[ProjectWorkspace] = None
        self._active_file: str = ""
        self._saved_content: str = ""
        self._is_dirty: bool = False
        self._last_snippet: str = ""
        self._pending_edit: Optional[ProposedEdit] = None
        self._chat_blocks: list[str] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 10, 12, 12)
        root.setSpacing(10)

        # Header
        header = QHBoxLayout()
        header.setSpacing(8)
        title = QLabel("</> Coding Helper")
        title.setStyleSheet("font-size: 14px; font-weight: 700; color: #ffffff;")
        header.addWidget(title)

        offline_pill = QLabel("OFFLINE")
        offline_pill.setStyleSheet(
            "background-color: rgba(16, 185, 129, 0.14); color: #34d399;"
            "border: 1px solid rgba(16, 185, 129, 0.35); border-radius: 7px;"
            "padding: 2px 7px; font-size: 10px; font-weight: 700;"
        )
        header.addWidget(offline_pill)
        header.addStretch(1)

        close_btn = QPushButton("✕")
        close_btn.setObjectName("navBtn")
        close_btn.setToolTip("Hide Coding Helper")
        close_btn.clicked.connect(self.close_requested.emit)
        header.addWidget(close_btn)
        root.addLayout(header)

        # Inner Tabs: Tutor Chat + Project Files
        self.tabs = QTabWidget()
        root.addWidget(self.tabs, 1)

        self._build_chat_tab()
        self._build_editor_tab()

        # Welcome message
        self._append_assistant_message(self._agent.help_text())

    # ------------------------------------------------------------------
    # Tab 1: Offline Tutor Chat
    # ------------------------------------------------------------------
    def _build_chat_tab(self) -> None:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 10, 0, 0)
        layout.setSpacing(8)

        self.chat_history = QTextBrowser()
        self.chat_history.setObjectName("chatHistory")
        self.chat_history.setOpenExternalLinks(False)
        self.chat_history.setOpenLinks(False)
        layout.addWidget(self.chat_history, 1)

        # Action bar for latest snippet / proposed file edit
        self.action_bar = QFrame()
        self.action_bar.setObjectName("ruleBox")
        action_layout = QHBoxLayout(self.action_bar)
        action_layout.setContentsMargins(8, 6, 8, 6)
        action_layout.setSpacing(6)

        self.btn_copy_snippet = QPushButton("Copy Code")
        self.btn_copy_snippet.setObjectName("quickCmdBtn")
        self.btn_copy_snippet.clicked.connect(self._copy_last_snippet)
        action_layout.addWidget(self.btn_copy_snippet)

        self.btn_insert_snippet = QPushButton("Insert in Editor")
        self.btn_insert_snippet.setObjectName("quickCmdBtn")
        self.btn_insert_snippet.clicked.connect(self._insert_last_snippet)
        action_layout.addWidget(self.btn_insert_snippet)

        self.btn_apply_edit = QPushButton("Review & Save…")
        self.btn_apply_edit.setObjectName("primaryBtn")
        self.btn_apply_edit.clicked.connect(self._review_pending_edit)
        action_layout.addWidget(self.btn_apply_edit)

        action_layout.addStretch(1)
        self.action_bar.hide()
        layout.addWidget(self.action_bar)

        # Quick command buttons
        quick_row = QHBoxLayout()
        quick_row.setSpacing(5)
        for label, cmd in (
            ("Check", "/check"),
            ("Explain", "/explain"),
            ("Format", "/format"),
            ("+HTML", "/new html"),
            ("+Python", "/new python"),
            ("Topics", "/topics"),
        ):
            btn = QPushButton(label)
            btn.setObjectName("quickCmdBtn")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _c=False, c=cmd: self._send_prompt(c))
            quick_row.addWidget(btn)
        quick_row.addStretch(1)
        layout.addLayout(quick_row)

        # Prompt input
        input_row = QHBoxLayout()
        input_row.setSpacing(6)
        self.prompt_input = QLineEdit()
        self.prompt_input.setPlaceholderText("Ask HTML, CSS, JS, Python, or type /help…")
        self.prompt_input.returnPressed.connect(self._on_submit_prompt)
        input_row.addWidget(self.prompt_input, 1)

        ask_btn = QPushButton("Ask")
        ask_btn.setObjectName("primaryBtn")
        ask_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        ask_btn.clicked.connect(self._on_submit_prompt)
        input_row.addWidget(ask_btn)
        layout.addLayout(input_row)

        self.tabs.addTab(tab, "Tutor Chat")

    # ------------------------------------------------------------------
    # Tab 2: Confined Project Folder Editor
    # ------------------------------------------------------------------
    def _build_editor_tab(self) -> None:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 10, 0, 0)
        layout.setSpacing(8)

        folder_row = QHBoxLayout()
        folder_row.setSpacing(6)

        open_btn = QPushButton("Open Folder…")
        open_btn.setObjectName("skyBtn")
        open_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        open_btn.clicked.connect(self._choose_folder)
        folder_row.addWidget(open_btn)

        self.btn_new_file = QPushButton("+ New")
        self.btn_new_file.setEnabled(False)
        self.btn_new_file.clicked.connect(self._create_new_file_buffer)
        folder_row.addWidget(self.btn_new_file)

        self.btn_refresh_files = QPushButton("↻")
        self.btn_refresh_files.setObjectName("navBtn")
        self.btn_refresh_files.setToolTip("Refresh file list")
        self.btn_refresh_files.setEnabled(False)
        self.btn_refresh_files.clicked.connect(self._refresh_file_list)
        folder_row.addWidget(self.btn_refresh_files)
        folder_row.addStretch(1)
        layout.addLayout(folder_row)

        self.folder_label = QLabel("No project folder selected (sandboxed to 1 chosen folder)")
        self.folder_label.setStyleSheet("font-size: 11px; color: #94a3b8;")
        self.folder_label.setWordWrap(True)
        layout.addWidget(self.folder_label)

        splitter = QSplitter(Qt.Orientation.Vertical)
        layout.addWidget(splitter, 1)

        self.file_list = QListWidget()
        self.file_list.setMinimumHeight(90)
        self.file_list.itemClicked.connect(self._on_file_item_clicked)
        splitter.addWidget(self.file_list)

        editor_wrap = QWidget()
        editor_col = QVBoxLayout(editor_wrap)
        editor_col.setContentsMargins(0, 4, 0, 0)
        editor_col.setSpacing(6)

        self.active_file_label = QLabel("Select or create a code file to edit")
        self.active_file_label.setStyleSheet(
            "font-size: 11px; font-weight: 600; color: #cbd5e1;"
            "font-family: 'JetBrains Mono', 'DejaVu Sans Mono', monospace;"
        )
        allowed_hint = ", ".join(sorted(ALLOWED_EXTENSIONS))
        self.active_file_label.setToolTip(f"Allowed file types: {allowed_hint}")
        editor_col.addWidget(self.active_file_label)

        self.code_editor = QPlainTextEdit()
        self.code_editor.setObjectName("codeEditor")
        self.code_editor.setPlaceholderText("Open a file or start a template with /new html or /new python…")
        self.code_editor.setTabStopDistance(QFontMetricsF(self.code_editor.font()).horizontalAdvance(" ") * 4)
        self.code_editor.textChanged.connect(self._on_editor_text_changed)
        editor_col.addWidget(self.code_editor, 1)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)

        btn_check = QPushButton("Check")
        btn_check.setObjectName("quickCmdBtn")
        btn_check.clicked.connect(lambda: self._run_editor_command("/check"))
        btn_row.addWidget(btn_check)

        btn_explain = QPushButton("Explain")
        btn_explain.setObjectName("quickCmdBtn")
        btn_explain.clicked.connect(lambda: self._run_editor_command("/explain"))
        btn_row.addWidget(btn_explain)

        btn_row.addStretch(1)

        self.btn_revert = QPushButton("Revert")
        self.btn_revert.setEnabled(False)
        self.btn_revert.clicked.connect(self._revert_active_file)
        btn_row.addWidget(self.btn_revert)

        self.btn_save = QPushButton("Review & Save…")
        self.btn_save.setObjectName("primaryBtn")
        self.btn_save.setEnabled(False)
        self.btn_save.clicked.connect(self._save_active_file_with_confirm)
        btn_row.addWidget(self.btn_save)

        editor_col.addLayout(btn_row)
        splitter.addWidget(editor_wrap)
        splitter.setSizes([130, 320])

        self.tabs.addTab(tab, "Project Files")

    # ------------------------------------------------------------------
    # Chat Helpers
    # ------------------------------------------------------------------
    def _refresh_chat_html(self) -> None:
        doc_html = (
            "<html><body style='margin:0;padding:0;color:#e2e8f0;font-size:12.5px;line-height:1.45;'>"
            + "".join(self._chat_blocks)
            + "</body></html>"
        )
        self.chat_history.setHtml(doc_html)
        scrollbar = self.chat_history.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def _append_user_message(self, text: str) -> None:
        safe = html.escape(text).replace("\n", "<br>")
        self._chat_blocks.append(
            "<div style='background:#1e293b;border:1px solid #334155;border-radius:10px;"
            "padding:8px 10px;margin:0 0 10px 24px;'>"
            "<div style='font-size:10px;font-weight:700;color:#38bdf8;margin-bottom:3px;'>YOU</div>"
            f"<div>{safe}</div></div>"
        )
        self._refresh_chat_html()

    def _append_assistant_message(
        self,
        text: str,
        code_snippet: str = "",
        language: str = "",
        blocked: bool = False,
    ) -> None:
        border = "#f43f5e" if blocked else "#10b981"
        label_color = "#fb7185" if blocked else "#34d399"
        body = _render_safe_markdown(text)
        code_block = ""
        if code_snippet:
            lang_hdr = html.escape(language.upper() or "CODE")
            safe_code = html.escape(code_snippet)
            code_block = (
                "<div style='margin-top:8px;background:#020617;border:1px solid #334155;"
                "border-radius:8px;padding:8px;overflow-x:auto;'>"
                f"<div style='font-size:10px;color:#94a3b8;margin-bottom:4px;'>{lang_hdr}</div>"
                f"<pre style='margin:0;color:#e2e8f0;font-family:monospace;font-size:11.5px;'>{safe_code}</pre>"
                "</div>"
            )
        self._chat_blocks.append(
            f"<div style='background:#0f172a;border:1px solid {border};border-radius:10px;"
            "padding:9px 11px;margin:0 12px 10px 0;'>"
            f"<div style='font-size:10px;font-weight:700;color:{label_color};margin-bottom:3px;'>"
            "OFFLINE HELPER</div>"
            f"<div>{body}</div>{code_block}</div>"
        )
        self._refresh_chat_html()

    def _on_submit_prompt(self) -> None:
        text = self.prompt_input.text().strip()
        if not text:
            return
        self.prompt_input.clear()
        self._send_prompt(text)

    def _send_prompt(self, prompt: str) -> None:
        self._append_user_message(prompt)
        response = self._agent.respond(
            prompt,
            policy=self._policy_provider(),
            active_file=self._active_file,
            active_code=self.code_editor.toPlainText(),
        )
        self._append_assistant_message(
            response.reply,
            code_snippet=response.code_snippet,
            language=response.snippet_language,
            blocked=response.blocked_by_filter,
        )

        self._last_snippet = response.code_snippet
        self._pending_edit = response.proposed_edit

        has_snippet = bool(self._last_snippet)
        has_edit = self._pending_edit is not None
        self.btn_copy_snippet.setVisible(has_snippet)
        self.btn_insert_snippet.setVisible(has_snippet)
        self.btn_apply_edit.setVisible(has_edit)
        if self._pending_edit is not None:
            self.btn_apply_edit.setText(f"Review & Save {self._pending_edit.rel_path}…")
        self.action_bar.setVisible(has_snippet or has_edit)

    def _run_editor_command(self, cmd: str) -> None:
        self.tabs.setCurrentIndex(0)
        self._send_prompt(cmd)

    def _copy_last_snippet(self) -> None:
        if self._last_snippet:
            clipboard = QApplication.clipboard()
            if clipboard is not None:
                clipboard.setText(self._last_snippet)

    def _insert_last_snippet(self) -> None:
        if not self._last_snippet:
            return
        self.tabs.setCurrentIndex(1)
        self.code_editor.insertPlainText(self._last_snippet)
        self.code_editor.setFocus()

    def _review_pending_edit(self) -> None:
        if self._pending_edit is None:
            return
        if self._workspace is None:
            if not self._choose_folder():
                return
        assert self._workspace is not None
        edit = self._pending_edit
        if self._confirm_and_write(edit.rel_path, edit.content, edit.summary):
            self._load_file_into_editor(edit.rel_path)
            self._refresh_file_list()
            self._append_assistant_message(f"Saved `{edit.rel_path}` after your approval.")
            self._pending_edit = None
            self.btn_apply_edit.hide()
            if not self._last_snippet:
                self.action_bar.hide()

    # ------------------------------------------------------------------
    # Project Folder Editor Helpers (strictly confined & confirm-gated)
    # ------------------------------------------------------------------
    def _choose_folder(self) -> bool:
        if not self._maybe_discard_unsaved():
            return False
        start_dir = str(self._workspace.root if self._workspace else Path.home())
        selected = QFileDialog.getExistingDirectory(self, "Choose Project Folder", start_dir)
        if not selected:
            return False
        try:
            self._workspace = ProjectWorkspace(Path(selected))
        except WorkspaceError as exc:
            QMessageBox.warning(self, "Invalid Folder", str(exc))
            return False

        self.folder_label.setText(f"Folder: {self._workspace.root.name}")
        self.folder_label.setToolTip(str(self._workspace.root))
        self.btn_new_file.setEnabled(True)
        self.btn_refresh_files.setEnabled(True)
        self._active_file = ""
        self._saved_content = ""
        self._is_dirty = False
        self.code_editor.blockSignals(True)
        self.code_editor.clear()
        self.code_editor.blockSignals(False)
        self._update_editor_header()
        self._refresh_file_list()
        return True

    def _refresh_file_list(self) -> None:
        self.file_list.clear()
        if self._workspace is None:
            return
        files = self._workspace.list_files()
        if not files:
            placeholder = QListWidgetItem("(No code files yet — click + New or try /new html)")
            placeholder.setFlags(Qt.ItemFlag.NoItemFlags)
            self.file_list.addItem(placeholder)
            return
        for rel in files:
            item = QListWidgetItem(rel)
            self.file_list.addItem(item)
            if rel == self._active_file:
                self.file_list.setCurrentItem(item)

    def has_unsaved_changes(self) -> bool:
        return self._is_dirty

    def confirm_discard_unsaved(self) -> bool:
        return self._maybe_discard_unsaved()

    def _maybe_discard_unsaved(self) -> bool:
        if not self._is_dirty:
            return True
        choice = QMessageBox.question(
            self,
            "Unsaved Changes",
            f"You have unsaved edits in {self._active_file or 'the editor'}. Discard them?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        return choice == QMessageBox.StandardButton.Yes

    def _on_file_item_clicked(self, item: QListWidgetItem) -> None:
        if not (item.flags() & Qt.ItemFlag.ItemIsEnabled):
            return
        rel = item.text()
        if rel == self._active_file:
            return
        if not self._maybe_discard_unsaved():
            return
        self._load_file_into_editor(rel)

    def _load_file_into_editor(self, rel_path: str) -> None:
        if self._workspace is None:
            return
        try:
            content = self._workspace.read_file(rel_path)
        except WorkspaceError as exc:
            QMessageBox.warning(self, "Cannot Open File", str(exc))
            return
        self._active_file = rel_path
        self._saved_content = content
        self._is_dirty = False
        self.code_editor.blockSignals(True)
        self.code_editor.setPlainText(content)
        self.code_editor.blockSignals(False)
        self._update_editor_header()

    def _create_new_file_buffer(self) -> None:
        if self._workspace is None:
            return
        if not self._maybe_discard_unsaved():
            return
        rel, ok = QInputDialog.getText(
            self,
            "New Project File",
            "Enter a relative filename (e.g., index.html, styles.css, main.py):",
        )
        if not ok or not rel.strip():
            return
        try:
            self._workspace.resolve_safe_path(rel.strip(), must_exist=False)
        except WorkspaceError as exc:
            QMessageBox.warning(self, "Invalid Filename", str(exc))
            return

        clean_rel = rel.strip().replace("\\", "/")
        if self._workspace.file_exists(clean_rel):
            self._load_file_into_editor(clean_rel)
            return

        self._active_file = clean_rel
        self._saved_content = ""
        self._is_dirty = True
        self.code_editor.blockSignals(True)
        self.code_editor.clear()
        self.code_editor.blockSignals(False)
        self._update_editor_header()
        self.code_editor.setFocus()

    def _on_editor_text_changed(self) -> None:
        current = self.code_editor.toPlainText()
        if self._active_file:
            exists = bool(self._workspace and self._workspace.file_exists(self._active_file))
            self._is_dirty = (current != self._saved_content) or (not exists)
        else:
            self._is_dirty = bool(current)
        self._update_editor_header()

    def _update_editor_header(self) -> None:
        if self._active_file:
            marker = "  • unsaved" if self._is_dirty else ""
            self.active_file_label.setText(f"{self._active_file}{marker}")
            exists = bool(self._workspace and self._workspace.file_exists(self._active_file))
            self.btn_save.setEnabled(self._workspace is not None and self._is_dirty)
            self.btn_revert.setEnabled(exists and self._is_dirty)
        else:
            self.active_file_label.setText("Select or create a code file to edit")
            self.btn_save.setEnabled(False)
            self.btn_revert.setEnabled(False)

    def _revert_active_file(self) -> None:
        if self._active_file and self._workspace and self._workspace.file_exists(self._active_file):
            self._load_file_into_editor(self._active_file)

    def _confirm_and_write(self, rel_path: str, content: str, summary: str) -> bool:
        if self._workspace is None:
            return False
        try:
            is_new = not self._workspace.file_exists(rel_path)
            diff_text = self._workspace.preview_diff(rel_path, content)
        except WorkspaceError as exc:
            QMessageBox.warning(self, "Cannot Save File", str(exc))
            return False

        if not is_new and not diff_text:
            QMessageBox.information(self, "No Changes", f"{rel_path} already matches the file on disk.")
            return False

        dialog = DiffConfirmDialog(rel_path, summary, diff_text, is_new, parent=self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return False

        try:
            self._workspace.write_file(rel_path, content, confirmed=True)
        except (WorkspaceError, OSError, PermissionError) as exc:
            QMessageBox.critical(self, "Save Failed", str(exc))
            return False
        return True

    def _save_active_file_with_confirm(self) -> None:
        if self._workspace is None or not self._active_file:
            return
        content = self.code_editor.toPlainText()
        if self._confirm_and_write(
            self._active_file,
            content,
            f"Manual edit from Project Files editor ({len(content.splitlines())} lines).",
        ):
            self._saved_content = content
            self._is_dirty = False
            self._update_editor_header()
            self._refresh_file_list()

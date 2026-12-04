"""Dark slate & emerald Qt stylesheet matching Nibble Search's visual theme."""

from __future__ import annotations

DARK_STYLESHEET = """
QMainWindow, QDialog {
    background-color: #020617;
    color: #f1f5f9;
    font-family: "Inter", "Segoe UI", "Cantarell", "Helvetica Neue", Arial, sans-serif;
    font-size: 13px;
}

QWidget {
    color: #f1f5f9;
}

QWidget#topBar {
    background-color: #0f172a;
    border-bottom: 1px solid #1e293b;
}

QWidget#homeView, QWidget#blockedView {
    background-color: #020617;
}

QWidget#agentPanel {
    background-color: #0f172a;
    border-left: 1px solid #1e293b;
}

QFrame#card, QFrame#infoCard, QFrame#blockedCard, QFrame#scopeCard, QFrame#profileCard {
    background-color: #0f172a;
    border: 1px solid #1e293b;
    border-radius: 16px;
}

QFrame#blockedCard {
    border: 1px solid rgba(244, 63, 94, 0.45);
}

QFrame#ruleBox, QFrame#adminBox, QFrame#overrideBanner {
    background-color: #020617;
    border: 1px solid #1e293b;
    border-radius: 12px;
}

QFrame#adminBox {
    background-color: rgba(245, 158, 11, 0.10);
    border: 1px solid rgba(245, 158, 11, 0.35);
}

QFrame#overrideBanner {
    background-color: rgba(14, 165, 233, 0.12);
    border: 1px solid rgba(14, 165, 233, 0.35);
}

QFrame#addressContainer {
    background-color: #020617;
    border: 1px solid #334155;
    border-radius: 12px;
}

QFrame#addressContainer[focused="true"] {
    border: 1px solid #10b981;
}

QFrame#homeSearchBox {
    background-color: #0f172a;
    border: 1px solid #334155;
    border-radius: 16px;
}

QLineEdit, QPlainTextEdit, QTextEdit, QComboBox, QListWidget {
    background-color: #020617;
    color: #f1f5f9;
    border: 1px solid #334155;
    border-radius: 10px;
    padding: 7px 11px;
    selection-background-color: #059669;
    selection-color: #ffffff;
}

QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus, QComboBox:focus {
    border: 1px solid #10b981;
}

QLineEdit#addressInput, QLineEdit#homeSearchInput {
    background-color: transparent;
    border: none;
    padding: 6px 4px;
}

QPlainTextEdit#codeEditor, QPlainTextEdit#diffViewer {
    font-family: "JetBrains Mono", "Fira Code", "Cascadia Code", "DejaVu Sans Mono", monospace;
    font-size: 12px;
    background-color: #020617;
    border: 1px solid #1e293b;
    border-radius: 10px;
    padding: 8px;
}

QTextBrowser#chatHistory {
    background-color: #020617;
    border: 1px solid #1e293b;
    border-radius: 12px;
    padding: 10px;
}

QPushButton {
    background-color: #1e293b;
    color: #e2e8f0;
    border: 1px solid #334155;
    border-radius: 10px;
    padding: 7px 13px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #334155;
    color: #ffffff;
}

QPushButton:disabled {
    background-color: #0f172a;
    color: #475569;
    border-color: #1e293b;
}

QPushButton#navBtn {
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 10px;
    min-width: 34px;
    max-width: 34px;
    min-height: 34px;
    max-height: 34px;
    padding: 0;
    font-size: 15px;
}

QPushButton#navBtn:hover {
    background-color: #1e293b;
}

QPushButton#navBtn:disabled {
    color: #475569;
    background-color: transparent;
}

QPushButton#primaryBtn {
    background-color: #059669;
    color: #ffffff;
    border: 1px solid #10b981;
}

QPushButton#primaryBtn:hover {
    background-color: #10b981;
}

QPushButton#skyBtn {
    background-color: #0284c7;
    color: #ffffff;
    border: 1px solid #0ea5e9;
}

QPushButton#skyBtn:hover {
    background-color: #0ea5e9;
}

QPushButton#amberBtn {
    background-color: #d97706;
    color: #ffffff;
    border: 1px solid #f59e0b;
}

QPushButton#amberBtn:hover {
    background-color: #f59e0b;
}

QPushButton#dangerBtn {
    background-color: rgba(225, 29, 72, 0.18);
    color: #fda4af;
    border: 1px solid rgba(244, 63, 94, 0.4);
}

QPushButton#dangerBtn:hover {
    background-color: rgba(225, 29, 72, 0.30);
}

QPushButton#bookmarkCard {
    background-color: #0f172a;
    border: 1px solid #1e293b;
    border-radius: 14px;
    padding: 14px;
    text-align: left;
}

QPushButton#bookmarkCard:hover {
    background-color: #1e293b;
    border: 1px solid rgba(16, 185, 129, 0.55);
}

QPushButton#chipBtn {
    background-color: #0f172a;
    color: #e2e8f0;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 4px 10px;
    font-size: 12px;
    font-weight: 500;
}

QPushButton#chipBtn:hover {
    border-color: #f43f5e;
    color: #fda4af;
}

QPushButton#bookmarkChip {
    background-color: #0f172a;
    color: #bae6fd;
    border: 1px solid rgba(14, 165, 233, 0.4);
    border-radius: 8px;
    padding: 4px 10px;
    font-size: 12px;
    font-weight: 500;
}

QPushButton#bookmarkChip:hover {
    border-color: #f43f5e;
    color: #fda4af;
}

QPushButton#quickCmdBtn {
    background-color: #1e293b;
    color: #34d399;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 4px 9px;
    font-size: 11px;
    font-weight: 600;
}

QPushButton#quickCmdBtn:hover {
    background-color: #059669;
    color: #ffffff;
    border-color: #10b981;
}

QLabel#shieldBadgeActive {
    background-color: rgba(16, 185, 129, 0.12);
    color: #34d399;
    border: 1px solid rgba(16, 185, 129, 0.32);
    border-radius: 10px;
    padding: 5px 10px;
    font-size: 11px;
    font-weight: 600;
}

QLabel#shieldBadgeAllowlist {
    background-color: rgba(245, 158, 11, 0.12);
    color: #fcd34d;
    border: 1px solid rgba(245, 158, 11, 0.35);
    border-radius: 10px;
    padding: 5px 10px;
    font-size: 11px;
    font-weight: 600;
}

QLabel#shieldBadgePaused {
    background-color: rgba(244, 63, 94, 0.14);
    color: #fda4af;
    border: 1px solid rgba(244, 63, 94, 0.35);
    border-radius: 10px;
    padding: 5px 10px;
    font-size: 11px;
    font-weight: 600;
}

QLabel#mutedLabel {
    color: #94a3b8;
}

QLabel#sectionLabel {
    color: #cbd5e1;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.6px;
}

QTabWidget::pane {
    border: none;
    background-color: #020617;
}

QTabBar {
    background-color: #0f172a;
}

QTabBar::tab {
    background-color: #020617;
    color: #94a3b8;
    border: 1px solid #1e293b;
    border-bottom: none;
    border-top-left-radius: 9px;
    border-top-right-radius: 9px;
    padding: 6px 14px;
    margin-right: 3px;
    margin-top: 4px;
    max-width: 210px;
    min-width: 90px;
}

QTabBar::tab:selected {
    background-color: #1e293b;
    color: #f8fafc;
    border-color: #334155;
    font-weight: 600;
}

QTabBar::tab:hover:!selected {
    background-color: #162033;
    color: #e2e8f0;
}

QProgressBar#loadProgress {
    background-color: #0f172a;
    border: none;
    max-height: 3px;
    min-height: 3px;
}

QProgressBar#loadProgress::chunk {
    background-color: #10b981;
}

QCheckBox {
    spacing: 8px;
    color: #f1f5f9;
    font-weight: 600;
}

QCheckBox::indicator {
    width: 18px;
    height: 18px;
    border-radius: 5px;
    border: 1px solid #475569;
    background-color: #020617;
}

QCheckBox::indicator:checked {
    background-color: #059669;
    border-color: #10b981;
}

QScrollArea {
    border: none;
    background-color: transparent;
}

QScrollBar:vertical {
    background: #020617;
    width: 9px;
    margin: 0;
}

QScrollBar::handle:vertical {
    background: #334155;
    border-radius: 4px;
    min-height: 24px;
}

QScrollBar::handle:vertical:hover {
    background: #475569;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}

QListWidget::item {
    padding: 5px 8px;
    border-radius: 6px;
}

QListWidget::item:selected {
    background-color: rgba(16, 185, 129, 0.22);
    color: #6ee7b7;
}

QListWidget::item:hover:!selected {
    background-color: #1e293b;
}

QComboBox::drop-down {
    border: none;
    width: 24px;
}

QComboBox QAbstractItemView {
    background-color: #0f172a;
    color: #f1f5f9;
    border: 1px solid #334155;
    selection-background-color: #059669;
}

QSplitter::handle {
    background-color: #1e293b;
    width: 3px;
}

QSplitter::handle:hover {
    background-color: #10b981;
}
"""

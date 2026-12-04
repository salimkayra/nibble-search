"""Application launcher for the Nibble Search Python desktop browser."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional

from nibble_search import APP_NAME, APP_ORG, __version__
from nibble_search.storage import AppStore


def _parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="nibble-search",
        description=f"{APP_NAME} ({APP_ORG}) — Desktop safe browser with offline coding helper.",
    )
    parser.add_argument(
        "--state-file",
        type=Path,
        default=None,
        help="Optional custom JSON file path for storing accounts and safety policies.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"{APP_NAME} {__version__}",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = _parse_args(argv)

    try:
        from PySide6.QtWidgets import QApplication
        from nibble_search.main_window import MainWindow
        from nibble_search.theme import DARK_STYLESHEET
    except ImportError as exc:
        print(
            f"Error: PySide6 (with Qt WebEngine) is required to run {APP_NAME}.\n"
            f"Missing dependency: {exc}\n\n"
            "Install it inside a virtual environment:\n"
            "  python3 -m venv .venv\n"
            "  source .venv/bin/activate   # Windows: .venv\\Scripts\\activate\n"
            "  pip install -r requirements.txt\n",
            file=sys.stderr,
        )
        return 1

    store = AppStore(path=args.state_file)
    app = QApplication(sys.argv[:1])
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(APP_ORG)
    app.setApplicationVersion(__version__)
    app.setStyleSheet(DARK_STYLESHEET)

    window = MainWindow(store)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())

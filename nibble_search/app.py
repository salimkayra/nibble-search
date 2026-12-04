"""Application launcher for the Nibble Search Python desktop browser."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import List, Optional

from nibble_search import APP_NAME, APP_ORG, __version__
from nibble_search.storage import AppStore


def _configure_linux_fontconfig() -> None:
    """Point bundled Qt/Chromium to /etc/fonts/fonts.conf when unset on Linux."""
    if not sys.platform.startswith("linux"):
        return
    if os.environ.get("FONTCONFIG_FILE") or os.environ.get("FONTCONFIG_PATH"):
        return
    default_conf = Path("/etc/fonts/fonts.conf")
    if default_conf.is_file():
        os.environ["FONTCONFIG_FILE"] = str(default_conf)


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
        "--verbose-js",
        action="store_true",
        help="Print webpage JavaScript console messages to the terminal.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"{APP_NAME} {__version__}",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = _parse_args(argv)
    _configure_linux_fontconfig()

    try:
        from PySide6.QtWidgets import QApplication
        from nibble_search.main_window import MainWindow
        from nibble_search.theme import DARK_STYLESHEET
    except ModuleNotFoundError as exc:
        print(
            f"Error: PySide6 (with Qt WebEngine) is required to run {APP_NAME}.\n"
            f"Missing Python module: {exc}\n\n"
            "Install it inside a virtual environment:\n"
            "  python3 -m venv .venv\n"
            "  source .venv/bin/activate   # Windows: .venv\\Scripts\\activate\n"
            "  pip install -r requirements.txt\n",
            file=sys.stderr,
        )
        return 1
    except ImportError as exc:
        print(
            f"Error: PySide6 is installed, but a required system library could not be loaded.\n"
            f"Details: {exc}\n\n"
            "On Rocky Linux / RHEL / Fedora, install the Qt runtime libraries:\n"
            "  sudo dnf install libatomic xcb-util-cursor xcb-util-wm xcb-util-keysyms xcb-util-renderutil\n"
            "On Ubuntu / Debian:\n"
            "  sudo apt install libatomic1 libxcb-cursor0 libxcb-icccm4 libxcb-keysyms1 libxcb-render-util0\n",
            file=sys.stderr,
        )
        return 1

    store = AppStore(path=args.state_file)
    app = QApplication(sys.argv[:1])
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(APP_ORG)
    app.setApplicationVersion(__version__)
    app.setStyleSheet(DARK_STYLESHEET)

    window = MainWindow(store, verbose_js=args.verbose_js)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())

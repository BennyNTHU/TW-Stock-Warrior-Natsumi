"""
#=============================================================================
#  TW Stocks Desktop App __main__.py - executable module for desktop startup.
#
#  Purpose
#  -------
#    - Launch the PySide6 desktop application from `python -m stocks_app`.
#    - Resolve the workspace root and hand control to the main window.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - Module entry point for the desktop stock application.
#
#  Notes for Future Developers
#  ---------------------------
#    - Keep startup work minimal so failures are easy to diagnose.
#=============================================================================
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from stocks_app.app_paths import get_bundle_root
from stocks_app.logging_config import configure_logging


def _prepare_windows_runtime_path() -> None:
    """Prepend Windows runtime DLL folders for the active interpreter."""

    if sys.platform != "win32":
        return
    env_root = Path(sys.executable).resolve().parent
    runtime_paths = [
        str(env_root),
        str(env_root / "Library" / "bin"),
        str(env_root / "Scripts"),
    ]
    os.environ["PATH"] = ";".join(runtime_paths + [os.environ.get("PATH", "")])
    os.environ.setdefault("QTWEBENGINE_DISABLE_SANDBOX", "1")
    os.environ.setdefault(
        "QTWEBENGINE_CHROMIUM_FLAGS",
        "--single-process --disable-gpu --disable-software-rasterizer --disable-features=RendererCodeIntegrity --no-sandbox",
    )


def main() -> int:
    """Launch the desktop application.

    Returns:
        Qt application exit code.
    """

    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--auto-exit-ms", type=int, default=None)
    parser.add_argument("--skip-initial-load", action="store_true")
    args, _ = parser.parse_known_args()

    _prepare_windows_runtime_path()
    from stocks_app.presentation.main_window import create_application

    log_path = configure_logging()
    workspace_root = get_bundle_root()
    load_on_startup = not args.skip_initial_load and os.environ.get("TW_STOCKS_APP_SKIP_INITIAL_LOAD") != "1"
    app, window = create_application(str(workspace_root), load_on_startup=load_on_startup)
    auto_exit_ms = args.auto_exit_ms if args.auto_exit_ms is not None else os.environ.get("TW_STOCKS_APP_AUTO_EXIT_MS")
    if auto_exit_ms:
        from PySide6.QtCore import QTimer

        QTimer.singleShot(int(auto_exit_ms), app.quit)
    window.show()
    import logging

    logging.getLogger(__name__).info("Application started | workspace_root=%s | log_path=%s", workspace_root, log_path)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())

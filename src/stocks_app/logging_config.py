"""
#=============================================================================
#  TW Stocks Desktop App logging_config.py - persistent runtime logging setup.
#
#  Purpose
#  -------
#    - Configure file-based application logging for development and packaged runs.
#    - Capture uncaught exceptions for later diagnostics.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - Logging setup for the desktop stock app and packaged builds.
#
#  Notes for Future Developers
#  ---------------------------
#    - Keep handlers idempotent so repeated startup calls stay safe.
#=============================================================================
"""

from __future__ import annotations

import logging
import os
import sys
import threading
from logging.handlers import RotatingFileHandler
from pathlib import Path

from stocks_app.app_paths import get_logs_root


LOG_FILENAME = "app.log"


def configure_logging() -> Path:
    """Configure persistent application logging and exception hooks.

    Returns:
        The full path to the active log file.
    """

    logs_root = get_logs_root()
    log_path = logs_root / LOG_FILENAME
    logger = logging.getLogger()
    if not any(isinstance(handler, RotatingFileHandler) and Path(handler.baseFilename) == log_path for handler in logger.handlers):
        logger.setLevel(logging.INFO)
        formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
        file_handler = RotatingFileHandler(log_path, maxBytes=1_000_000, backupCount=5, encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    logging.captureWarnings(True)
    sys.excepthook = _build_exception_hook(log_path)
    threading.excepthook = _thread_exception_hook
    logging.getLogger(__name__).info("Logging initialized | log_path=%s | pid=%s", log_path, os.getpid())
    return log_path


def _build_exception_hook(log_path: Path):
    """Build the uncaught exception hook bound to the current log file."""

    def _hook(exc_type, exc_value, exc_traceback) -> None:
        """Log uncaught exceptions and continue with the default hook."""

        logging.getLogger(__name__).exception("Uncaught exception | log_path=%s", log_path, exc_info=(exc_type, exc_value, exc_traceback))
        sys.__excepthook__(exc_type, exc_value, exc_traceback)

    return _hook


def _thread_exception_hook(args: threading.ExceptHookArgs) -> None:
    """Log uncaught thread exceptions."""

    logging.getLogger(__name__).exception(
        "Uncaught thread exception | thread=%s",
        getattr(args.thread, "name", "unknown"),
        exc_info=(args.exc_type, args.exc_value, args.exc_traceback),
    )

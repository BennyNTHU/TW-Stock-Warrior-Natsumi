"""
#=============================================================================
#  TW Stocks Desktop App app_paths.py - runtime path helpers for dev and builds.
#
#  Purpose
#  -------
#    - Resolve bundle, cache, and log directories across development and builds.
#    - Keep writable paths away from packaged application folders.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - Runtime path management for the packaged desktop application.
#
#  Notes for Future Developers
#  ---------------------------
#    - User-writable state is stored under LocalAppData on Windows.
#=============================================================================
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from stocks_app.domain.constants import APP_NAME


def get_bundle_root() -> Path:
    """Return the read-only application bundle root.

    Returns:
        The repository root in development or the PyInstaller bundle root.
    """

    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS"))
    return Path(__file__).resolve().parents[2]


def get_user_data_root() -> Path:
    """Return the user-writable application data root.

    Returns:
        A writable directory under LocalAppData on Windows or the home directory
        fallback on other platforms.
    """

    return _resolve_writable_directory()


def get_cache_root() -> Path:
    """Return the cache directory used by the application."""

    return _resolve_writable_directory("cache")


def get_logs_root() -> Path:
    """Return the directory used for runtime log files."""

    return _resolve_writable_directory("logs")


def _resolve_writable_directory(*parts: str) -> Path:
    """Return the first writable runtime directory from the fallback chain.

    Args:
        *parts: Optional child path segments to create under each candidate root.

    Returns:
        A writable directory path for application state.
    """

    for candidate_root in _iter_user_data_candidates():
        candidate = candidate_root.joinpath(*parts) if parts else candidate_root
        try:
            candidate.mkdir(parents=True, exist_ok=True)
            return candidate
        except OSError:
            continue
    fallback = Path.cwd() / ".appdata"
    if parts:
        fallback = fallback.joinpath(*parts)
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback


def _iter_user_data_candidates() -> list[Path]:
    """Return ordered writable-root candidates for runtime state.

    Returns:
        A prioritized list of directories to try for cache and logs.
    """

    candidates: list[Path] = []
    app_folder_name = APP_NAME.replace(" ", "")
    if sys.platform == "win32":
        local_app_data = os.environ.get("LOCALAPPDATA")
        base = Path(local_app_data) if local_app_data else Path.home() / "AppData" / "Local"
        candidates.append(base / app_folder_name)
    else:
        candidates.append(Path.home() / ".local" / "share" / app_folder_name)
    if getattr(sys, "frozen", False):
        candidates.append(Path(sys.executable).resolve().parent / ".appdata")
    candidates.append(get_bundle_root() / ".appdata")
    candidates.append(Path.cwd() / ".appdata")
    return candidates

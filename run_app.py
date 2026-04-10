"""
#=============================================================================
#  TW Stocks Desktop App run_app.py - repository-local launcher for the app.
#
#  Purpose
#  -------
#    - Launch the desktop application without requiring editable installation.
#    - Add `src` to `sys.path` for local development workflows.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - Local launcher for the notebook refactor desktop app.
#
#  Notes for Future Developers
#  ---------------------------
#    - Keep this script minimal and avoid duplicating application logic.
#=============================================================================
"""

from __future__ import annotations

import sys
import os
from pathlib import Path


def _prepare_windows_runtime_path() -> None:
    """Prepend the active interpreter's runtime directories on Windows.

    This helps direct launches of a conda environment's `python.exe` find
    compiled dependency DLLs such as NumPy, SciPy, and Qt binaries.
    """

    if sys.platform != "win32":
        return
    python_path = Path(sys.executable).resolve()
    env_root = python_path.parent
    runtime_paths = [
        str(env_root),
        str(env_root / "Library" / "bin"),
        str(env_root / "Scripts"),
    ]
    existing = os.environ.get("PATH", "")
    os.environ["PATH"] = ";".join(runtime_paths + [existing])
    os.environ.setdefault("QTWEBENGINE_DISABLE_SANDBOX", "1")
    os.environ.setdefault(
        "QTWEBENGINE_CHROMIUM_FLAGS",
        "--single-process --disable-gpu --disable-software-rasterizer --disable-features=RendererCodeIntegrity --no-sandbox",
    )


def main() -> int:
    """Launch the repository-local desktop application.

    Returns:
        Process exit code from the Qt application.
    """

    root = Path(__file__).resolve().parent
    _prepare_windows_runtime_path()
    sys.path.insert(0, str(root / "src"))
    from stocks_app.logging_config import configure_logging

    configure_logging()
    from stocks_app.__main__ import main as app_main

    return app_main()


if __name__ == "__main__":
    raise SystemExit(main())

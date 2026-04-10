"""
#=============================================================================
#  TW Stocks Desktop App test_gui_smoke.py - optional GUI smoke tests.
#
#  Purpose
#  -------
#    - Verify the desktop window can be constructed in supported environments.
#    - Catch basic UI wiring errors without deep interaction coverage.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - Optional smoke coverage for the PySide6 UI.
#
#  Notes for Future Developers
#  ---------------------------
#    - Skip gracefully when PySide6 is not installed or unavailable in CI.
#=============================================================================
"""

from __future__ import annotations

import pytest


def test_main_window_can_be_created(workspace_root) -> None:
    """Ensure the main window can be instantiated when PySide6 is available."""

    pytest.importorskip("PySide6")
    from stocks_app.presentation.main_window import create_application

    app, window = create_application(str(workspace_root))
    assert window.windowTitle()
    window.close()
    app.quit()

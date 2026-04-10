"""
#=============================================================================
#  TW Stocks Desktop App test_cache_repository.py - cache repository tests.
#
#  Purpose
#  -------
#    - Verify cache save and load behavior for market-data frames.
#    - Protect the offline and repeat-fetch workflows of the application.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - Unit tests for the file cache repository.
#
#  Notes for Future Developers
#  ---------------------------
#    - Use a temporary directory to keep tests isolated.
#=============================================================================
"""

from __future__ import annotations

from pathlib import Path

from stocks_app.infrastructure.cache import FileCacheRepository


def test_cache_repository_round_trip(workspace_root, synthetic_history) -> None:
    """Ensure cached frames can be saved and loaded successfully."""

    cache_root = Path(workspace_root) / ".cache" / "test-cache"
    repository = FileCacheRepository(cache_root)
    repository.save("sample_key", synthetic_history, {"source": "test"})
    payload = repository.load("sample_key")
    assert payload is not None
    assert payload.metadata["source"] == "test"
    assert payload.frame.shape == synthetic_history.shape

"""
#=============================================================================
#  TW Stocks Desktop App cache.py - file-based cache repository for market data.
#
#  Purpose
#  -------
#    - Persist fetched market data on disk with a simple TTL policy.
#    - Reduce unnecessary network calls and improve offline resilience.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - History caching for the desktop app.
#
#  Notes for Future Developers
#  ---------------------------
#    - CSV is used intentionally to avoid heavy binary dependencies.
#=============================================================================
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd

from stocks_app.domain.constants import DEFAULT_CACHE_TTL_HOURS, DEFAULT_TIMEZONE


@dataclass(slots=True, frozen=True)
class CachePayload:
    """Represent a loaded cache payload.

    Args:
        frame: Cached DataFrame.
        metadata: Stored metadata associated with the frame.
    """

    frame: pd.DataFrame
    metadata: dict[str, Any]


class FileCacheRepository:
    """Store and retrieve cached history frames from the local filesystem."""

    def __init__(self, root: Path, ttl_hours: int = DEFAULT_CACHE_TTL_HOURS) -> None:
        """Initialize the file cache repository.

        Args:
            root: Root directory used for cache storage.
            ttl_hours: Time-to-live for cached files.
        """

        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.ttl = timedelta(hours=ttl_hours)

    def _slugify(self, value: str) -> str:
        """Return a filesystem-safe slug for a cache key fragment."""

        return "".join(character if character.isalnum() else "_" for character in value)

    def _base_path(self, key: str) -> Path:
        """Return the base path for a cache key."""

        return self.root / self._slugify(key)

    def load(self, key: str) -> CachePayload | None:
        """Load a cache entry if it exists and is still fresh.

        Args:
            key: Cache key for the requested dataset.

        Returns:
            A `CachePayload` when a fresh cache entry exists, otherwise `None`.
        """

        base = self._base_path(key)
        csv_path = base.with_suffix(".csv")
        json_path = base.with_suffix(".json")
        if not csv_path.exists() or not json_path.exists():
            return None
        metadata = json.loads(json_path.read_text(encoding="utf-8"))
        created_at = datetime.fromisoformat(metadata["created_at"])
        if datetime.now(created_at.tzinfo) - created_at > self.ttl:
            return None
        frame = pd.read_csv(csv_path, index_col=0, parse_dates=True)
        if frame.empty:
            return None
        if frame.index.tz is None:
            frame.index = frame.index.tz_localize(DEFAULT_TIMEZONE)
        else:
            frame.index = frame.index.tz_convert(DEFAULT_TIMEZONE)
        return CachePayload(frame=frame, metadata=metadata)

    def save(self, key: str, frame: pd.DataFrame, metadata: dict[str, Any] | None = None) -> None:
        """Persist a frame and metadata to the cache.

        Args:
            key: Cache key for the requested dataset.
            frame: Market-data frame to cache.
            metadata: Optional metadata payload.
        """

        if frame.empty:
            return
        base = self._base_path(key)
        csv_path = base.with_suffix(".csv")
        json_path = base.with_suffix(".json")
        frame.to_csv(csv_path)
        payload = {
            "created_at": pd.Timestamp.now(tz=DEFAULT_TIMEZONE).isoformat(),
            **(metadata or {}),
        }
        json_path.write_text(json.dumps(payload, ensure_ascii=True, indent=2), encoding="utf-8")

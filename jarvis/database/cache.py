"""Simple JSON file cache with TTL support."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any


class JSONCache:
    """Disk-backed JSON cache keyed by string."""

    def __init__(self, cache_dir: Path) -> None:
        self._dir = cache_dir
        self._dir.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        safe = "".join(c if c.isalnum() or c in "-_." else "_" for c in key)
        return self._dir / f"{safe}.json"

    def set(self, key: str, value: Any, ttl_seconds: float | None = None) -> None:
        payload = {
            "value": value,
            "expires_at": time.time() + ttl_seconds if ttl_seconds else None,
        }
        self._path(key).write_text(json.dumps(payload), encoding="utf-8")

    def get(self, key: str, default: Any = None) -> Any:
        path = self._path(key)
        if not path.exists():
            return default
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return default
        expires_at = payload.get("expires_at")
        if expires_at is not None and time.time() > expires_at:
            path.unlink(missing_ok=True)
            return default
        return payload.get("value", default)

    def invalidate(self, key: str) -> None:
        self._path(key).unlink(missing_ok=True)

"""Short-term memory: bounded in-process working memory."""

from __future__ import annotations

from collections import deque
from typing import Any


class ShortTermMemory:
    """A bounded FIFO of recent items (facts, observations, messages)."""

    def __init__(self, capacity: int = 50) -> None:
        self._items: deque[Any] = deque(maxlen=capacity)

    def add(self, item: Any) -> None:
        self._items.append(item)

    def recent(self, n: int | None = None) -> list[Any]:
        items = list(self._items)
        return items if n is None else items[-n:]

    def clear(self) -> None:
        self._items.clear()

    def __len__(self) -> int:
        return len(self._items)

"""Memory subsystem tests (SQLite + fallback semantic store)."""

from __future__ import annotations

from pathlib import Path

from jarvis.database.cache import JSONCache
from jarvis.database.sqlite import SQLiteStore
from jarvis.memory.manager import MemoryManager
from jarvis.memory.semantic import SemanticMemory
from jarvis.memory.short_term import ShortTermMemory


def test_short_term_bounded() -> None:
    memory = ShortTermMemory(capacity=3)
    for i in range(5):
        memory.add(i)
    assert memory.recent() == [2, 3, 4]


def test_conversation_persistence(tmp_path: Path) -> None:
    store = SQLiteStore(tmp_path / "test.db")
    manager = MemoryManager(store, SemanticMemory(tmp_path / "chroma"))
    conv = manager.new_conversation("Test")
    manager.remember_message(conv, "user", "hello")
    manager.remember_message(conv, "assistant", "hi there")
    messages = manager.conversation(conv)
    assert [m["role"] for m in messages] == ["user", "assistant"]
    store.close()


def test_preferences(tmp_path: Path) -> None:
    store = SQLiteStore(tmp_path / "test.db")
    manager = MemoryManager(store, SemanticMemory(tmp_path / "chroma"))
    manager.set_preference("editor", "vscode")
    assert manager.get_preference("editor") == "vscode"
    store.close()


def test_json_cache_ttl(tmp_path: Path) -> None:
    cache = JSONCache(tmp_path)
    cache.set("key", {"a": 1})
    assert cache.get("key") == {"a": 1}
    cache.set("expiring", "x", ttl_seconds=-1)
    assert cache.get("expiring") is None

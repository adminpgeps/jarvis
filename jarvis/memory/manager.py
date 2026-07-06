"""Unified memory manager combining all memory tiers.

Tiers:
- short-term: bounded in-process working memory
- conversation: SQLite message history
- long-term / project / preferences: SQLite tables
- semantic: ChromaDB vector store
"""

from __future__ import annotations

from typing import Any

from jarvis.database.sqlite import SQLiteStore
from jarvis.memory.semantic import SemanticMemory
from jarvis.memory.short_term import ShortTermMemory


class MemoryManager:
    """Facade over all memory tiers."""

    def __init__(self, store: SQLiteStore, semantic: SemanticMemory) -> None:
        self.short_term = ShortTermMemory()
        self._store = store
        self._semantic = semantic

    # -- conversation memory ------------------------------------------------

    def new_conversation(self, title: str = "") -> str:
        return self._store.create_conversation(title)

    def remember_message(self, conversation_id: str, role: str, content: str) -> None:
        self._store.add_message(conversation_id, role, content)
        self.short_term.add({"role": role, "content": content})

    def conversation(self, conversation_id: str) -> list[dict]:
        return self._store.get_messages(conversation_id)

    def conversations(self) -> list[dict]:
        return self._store.list_conversations()

    # -- long-term / semantic memory -----------------------------------------

    def remember(self, text: str, kind: str = "fact", **metadata: Any) -> str:
        """Store a long-term memory in the vector store."""
        return self._semantic.add(text, {"kind": kind, **metadata})

    def recall(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        """Semantic search over long-term memories."""
        return self._semantic.search(query, limit)

    # -- preferences ----------------------------------------------------------

    def set_preference(self, key: str, value: str) -> None:
        self._store.set_preference(key, value)
        self._semantic.add(f"User preference: {key} = {value}", {"kind": "preference"})

    def get_preference(self, key: str, default: str | None = None) -> str | None:
        return self._store.get_preference(key, default)

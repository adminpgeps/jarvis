"""Semantic (vector) memory backed by ChromaDB.

ChromaDB is optional; when unavailable, an in-memory keyword fallback keeps
the rest of the system working (useful for tests and minimal installs).
"""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

try:
    import chromadb

    _HAS_CHROMA = True
except ImportError:  # pragma: no cover - optional dependency
    _HAS_CHROMA = False


class SemanticMemory:
    """Vector store for documents, conversations, preferences, and projects."""

    def __init__(self, persist_dir: Path, collection: str = "jarvis") -> None:
        self._fallback: list[dict[str, Any]] = []
        if _HAS_CHROMA:
            self._client = chromadb.PersistentClient(path=str(persist_dir))
            self._collection = self._client.get_or_create_collection(collection)
        else:
            self._client = None
            self._collection = None

    def add(self, text: str, metadata: dict[str, Any] | None = None) -> str:
        doc_id = uuid.uuid4().hex
        if self._collection is not None:
            self._collection.add(
                ids=[doc_id], documents=[text], metadatas=[metadata or {"kind": "note"}]
            )
        else:
            self._fallback.append({"id": doc_id, "text": text, "metadata": metadata or {}})
        return doc_id

    def search(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        if self._collection is not None:
            result = self._collection.query(query_texts=[query], n_results=limit)
            docs = result.get("documents", [[]])[0]
            metas = result.get("metadatas", [[]])[0]
            ids = result.get("ids", [[]])[0]
            return [
                {"id": i, "text": d, "metadata": m or {}}
                for i, d, m in zip(ids, docs, metas, strict=False)
            ]
        words = set(query.lower().split())
        scored = [(len(words & set(item["text"].lower().split())), item) for item in self._fallback]
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [item for score, item in scored[:limit] if score > 0]

    def delete(self, doc_id: str) -> None:
        if self._collection is not None:
            self._collection.delete(ids=[doc_id])
        else:
            self._fallback = [item for item in self._fallback if item["id"] != doc_id]

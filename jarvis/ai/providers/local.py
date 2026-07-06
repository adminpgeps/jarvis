"""Local (in-process) provider for offline mode and testing.

Wraps a user-supplied callable, or falls back to a deterministic echo response.
Useful for unit tests and running JARVIS with no network access.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable

from jarvis.ai.base import AIProvider, ChatMessage, ChatResponse


class LocalProvider(AIProvider):
    """Deterministic offline provider."""

    name = "local"

    def __init__(self, responder: Callable[[list[ChatMessage]], str] | None = None) -> None:
        self._responder = responder or self._default_responder

    @staticmethod
    def _default_responder(messages: list[ChatMessage]) -> str:
        last_user = next((m for m in reversed(messages) if m.role == "user"), None)
        return f"[local] {last_user.content if last_user else ''}"

    async def chat(
        self,
        messages: list[ChatMessage],
        *,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> ChatResponse:
        return ChatResponse(
            content=self._responder(messages), model=model or "local", provider=self.name
        )

    async def stream(
        self,
        messages: list[ChatMessage],
        *,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        for word in self._responder(messages).split(" "):
            yield word + " "

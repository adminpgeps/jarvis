"""Provider-agnostic chat interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from typing import Any, Literal

from pydantic import BaseModel, Field

Role = Literal["system", "user", "assistant", "tool"]


class ChatMessage(BaseModel):
    """A single message in a chat conversation."""

    role: Role
    content: str
    name: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ChatResponse(BaseModel):
    """A completed model response."""

    content: str
    model: str
    provider: str
    usage: dict[str, int] = Field(default_factory=dict)
    raw: dict[str, Any] = Field(default_factory=dict)


class AIProvider(ABC):
    """Abstract base class for all AI providers.

    Implementations: OllamaProvider, OpenAIProvider, ClaudeProvider,
    GeminiProvider, LocalProvider.
    """

    name: str = "base"

    @abstractmethod
    async def chat(
        self,
        messages: list[ChatMessage],
        *,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> ChatResponse:
        """Return a complete response for the given conversation."""

    @abstractmethod
    def stream(
        self,
        messages: list[ChatMessage],
        *,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        """Yield response tokens as they are produced."""

    async def health_check(self) -> bool:
        """Return True if the provider is reachable."""
        try:
            await self.chat([ChatMessage(role="user", content="ping")], max_tokens=1)
            return True
        except Exception:
            return False

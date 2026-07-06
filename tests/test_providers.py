"""AI provider abstraction tests."""

from __future__ import annotations

import pytest

from jarvis.ai.base import ChatMessage
from jarvis.ai.factory import create_provider
from jarvis.ai.providers import (
    ClaudeProvider,
    GeminiProvider,
    LocalProvider,
    OllamaProvider,
    OpenAIProvider,
)
from jarvis.core.config import AISettings


def test_factory_builds_all_providers() -> None:
    cases = {
        "ollama": OllamaProvider,
        "openai": OpenAIProvider,
        "claude": ClaudeProvider,
        "gemini": GeminiProvider,
        "local": LocalProvider,
    }
    for name, cls in cases.items():
        provider = create_provider(AISettings(provider=name))
        assert isinstance(provider, cls)


def test_factory_rejects_unknown() -> None:
    with pytest.raises(ValueError):
        create_provider(AISettings(provider="nope"))


def test_default_is_ollama_nemotron() -> None:
    settings = AISettings()
    assert settings.provider == "ollama"
    assert settings.model == "nemotron-3-super:cloud"


async def test_local_provider_chat_and_stream() -> None:
    provider = LocalProvider()
    response = await provider.chat([ChatMessage(role="user", content="hi")])
    assert response.content == "[local] hi"
    tokens = [t async for t in provider.stream([ChatMessage(role="user", content="a b")])]
    assert "".join(tokens).strip() == "[local] a b"

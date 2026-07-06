"""Factory that builds the configured AI provider."""

from __future__ import annotations

from jarvis.ai.base import AIProvider
from jarvis.ai.providers import (
    ClaudeProvider,
    GeminiProvider,
    LocalProvider,
    OllamaProvider,
    OpenAIProvider,
)
from jarvis.core.config import AISettings


def create_provider(settings: AISettings) -> AIProvider:
    """Instantiate the provider named in settings.

    Supported values: ``ollama`` (default), ``openai``, ``claude``, ``gemini``,
    ``local``.
    """
    name = settings.provider.lower()
    if name == "ollama":
        return OllamaProvider(
            host=settings.ollama_host,
            model=settings.model,
            timeout=settings.request_timeout_seconds,
        )
    if name == "openai":
        return OpenAIProvider(
            api_key=settings.openai_api_key,
            model=settings.model,
            timeout=settings.request_timeout_seconds,
        )
    if name == "claude":
        return ClaudeProvider(
            api_key=settings.anthropic_api_key,
            model=settings.model,
            timeout=settings.request_timeout_seconds,
        )
    if name == "gemini":
        return GeminiProvider(
            api_key=settings.gemini_api_key,
            model=settings.model,
            timeout=settings.request_timeout_seconds,
        )
    if name == "local":
        return LocalProvider()
    raise ValueError(f"Unknown AI provider: {settings.provider}")

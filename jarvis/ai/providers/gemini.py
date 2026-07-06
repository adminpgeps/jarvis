"""Google Gemini provider."""

from __future__ import annotations

from collections.abc import AsyncIterator

import httpx

from jarvis.ai.base import AIProvider, ChatMessage, ChatResponse
from jarvis.core.errors import ProviderError

_BASE = "https://generativelanguage.googleapis.com/v1beta/models"


class GeminiProvider(AIProvider):
    """Google Generative Language API."""

    name = "gemini"

    def __init__(
        self, api_key: str, model: str = "gemini-2.0-flash", timeout: float = 120.0
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._timeout = timeout

    @staticmethod
    def _convert(messages: list[ChatMessage]) -> tuple[dict | None, list[dict]]:
        system = "\n".join(m.content for m in messages if m.role == "system")
        system_instruction = {"parts": [{"text": system}]} if system else None
        contents = [
            {
                "role": "model" if m.role == "assistant" else "user",
                "parts": [{"text": m.content}],
            }
            for m in messages
            if m.role != "system"
        ]
        return system_instruction, contents

    def _payload(
        self,
        messages: list[ChatMessage],
        temperature: float | None,
        max_tokens: int | None,
    ) -> dict:
        system_instruction, contents = self._convert(messages)
        payload: dict = {"contents": contents}
        if system_instruction:
            payload["systemInstruction"] = system_instruction
        config: dict = {}
        if temperature is not None:
            config["temperature"] = temperature
        if max_tokens is not None:
            config["maxOutputTokens"] = max_tokens
        if config:
            payload["generationConfig"] = config
        return payload

    async def chat(
        self,
        messages: list[ChatMessage],
        *,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> ChatResponse:
        model_name = model or self._model
        url = f"{_BASE}/{model_name}:generateContent?key={self._api_key}"
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.post(url, json=self._payload(messages, temperature, max_tokens))
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPError as exc:
            raise ProviderError(f"Gemini request failed: {exc}") from exc
        parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
        usage = data.get("usageMetadata", {})
        return ChatResponse(
            content="".join(p.get("text", "") for p in parts),
            model=model_name,
            provider=self.name,
            usage={
                "prompt_tokens": usage.get("promptTokenCount", 0),
                "completion_tokens": usage.get("candidatesTokenCount", 0),
            },
            raw=data,
        )

    async def stream(
        self,
        messages: list[ChatMessage],
        *,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        # The REST streaming endpoint returns chunked JSON; for simplicity we
        # fall back to a single-shot response yielded as one chunk.
        response = await self.chat(
            messages, model=model, temperature=temperature, max_tokens=max_tokens
        )
        yield response.content

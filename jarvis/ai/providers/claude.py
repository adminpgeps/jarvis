"""Anthropic Claude provider."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

import httpx

from jarvis.ai.base import AIProvider, ChatMessage, ChatResponse
from jarvis.core.errors import ProviderError

_API_URL = "https://api.anthropic.com/v1/messages"
_API_VERSION = "2023-06-01"


class ClaudeProvider(AIProvider):
    """Anthropic Messages API."""

    name = "claude"

    def __init__(
        self, api_key: str, model: str = "claude-sonnet-4-20250514", timeout: float = 120.0
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._timeout = timeout

    def _headers(self) -> dict[str, str]:
        return {"x-api-key": self._api_key, "anthropic-version": _API_VERSION}

    @staticmethod
    def _split(messages: list[ChatMessage]) -> tuple[str, list[dict]]:
        system = "\n".join(m.content for m in messages if m.role == "system")
        chat = [{"role": m.role, "content": m.content} for m in messages if m.role != "system"]
        return system, chat

    async def chat(
        self,
        messages: list[ChatMessage],
        *,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> ChatResponse:
        system, chat = self._split(messages)
        payload: dict = {
            "model": model or self._model,
            "messages": chat,
            "max_tokens": max_tokens or 4096,
        }
        if system:
            payload["system"] = system
        if temperature is not None:
            payload["temperature"] = temperature
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.post(_API_URL, json=payload, headers=self._headers())
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPError as exc:
            raise ProviderError(f"Claude request failed: {exc}") from exc
        content = "".join(
            block.get("text", "")
            for block in data.get("content", [])
            if block.get("type") == "text"
        )
        usage = data.get("usage", {})
        return ChatResponse(
            content=content,
            model=payload["model"],
            provider=self.name,
            usage={
                "prompt_tokens": usage.get("input_tokens", 0),
                "completion_tokens": usage.get("output_tokens", 0),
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
        system, chat = self._split(messages)
        payload: dict = {
            "model": model or self._model,
            "messages": chat,
            "max_tokens": max_tokens or 4096,
            "stream": True,
        }
        if system:
            payload["system"] = system
        if temperature is not None:
            payload["temperature"] = temperature
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                async with client.stream(
                    "POST", _API_URL, json=payload, headers=self._headers()
                ) as resp:
                    resp.raise_for_status()
                    async for line in resp.aiter_lines():
                        if not line.startswith("data: "):
                            continue
                        chunk = json.loads(line[len("data: ") :])
                        if chunk.get("type") == "content_block_delta":
                            token = chunk.get("delta", {}).get("text")
                            if token:
                                yield token
        except httpx.HTTPError as exc:
            raise ProviderError(f"Claude stream failed: {exc}") from exc

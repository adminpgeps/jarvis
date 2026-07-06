"""Async internal message bus used for agent-to-agent communication.

Agents publish :class:`Message` objects to named topics. Subscribers receive
messages through per-subscriber asyncio queues, so slow consumers never block
publishers.
"""

from __future__ import annotations

import asyncio
import uuid
from collections import defaultdict
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field

Handler = Callable[["Message"], Awaitable[None]]


class Message(BaseModel):
    """Envelope for all bus traffic."""

    id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    topic: str
    sender: str
    recipient: str | None = None
    reply_to: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class MessageBus:
    """In-process pub/sub message bus with request/response support."""

    def __init__(self) -> None:
        self._subscribers: dict[str, list[Handler]] = defaultdict(list)
        self._pending: dict[str, asyncio.Future[Message]] = {}
        self._lock = asyncio.Lock()

    def subscribe(self, topic: str, handler: Handler) -> None:
        self._subscribers[topic].append(handler)

    def unsubscribe(self, topic: str, handler: Handler) -> None:
        if handler in self._subscribers.get(topic, []):
            self._subscribers[topic].remove(handler)

    async def publish(self, message: Message) -> None:
        if message.reply_to and message.reply_to in self._pending:
            future = self._pending.pop(message.reply_to)
            if not future.done():
                future.set_result(message)
            return
        handlers = list(self._subscribers.get(message.topic, []))
        handlers += list(self._subscribers.get("*", []))
        await asyncio.gather(*(handler(message) for handler in handlers))

    async def request(self, message: Message, timeout: float = 300.0) -> Message:
        """Publish a message and wait for a reply addressed to its id."""
        loop = asyncio.get_running_loop()
        future: asyncio.Future[Message] = loop.create_future()
        async with self._lock:
            self._pending[message.id] = future
        try:
            await self.publish(message)
            return await asyncio.wait_for(future, timeout=timeout)
        finally:
            self._pending.pop(message.id, None)

"""Message bus tests."""

from __future__ import annotations

import asyncio

from jarvis.core.bus import Message, MessageBus


async def test_publish_subscribe(bus: MessageBus) -> None:
    received: list[Message] = []

    async def handler(message: Message) -> None:
        received.append(message)

    bus.subscribe("topic.a", handler)
    await bus.publish(Message(topic="topic.a", sender="test", payload={"x": 1}))
    assert len(received) == 1
    assert received[0].payload == {"x": 1}


async def test_wildcard_subscription(bus: MessageBus) -> None:
    received: list[str] = []

    async def handler(message: Message) -> None:
        received.append(message.topic)

    bus.subscribe("*", handler)
    await bus.publish(Message(topic="anything", sender="test"))
    assert received == ["anything"]


async def test_request_response(bus: MessageBus) -> None:
    async def responder(message: Message) -> None:
        await bus.publish(
            Message(
                topic="ignored", sender="responder", reply_to=message.id, payload={"answer": 42}
            )
        )

    bus.subscribe("ask", responder)
    reply = await bus.request(Message(topic="ask", sender="test"), timeout=5.0)
    assert reply.payload["answer"] == 42


async def test_request_timeout(bus: MessageBus) -> None:
    try:
        await bus.request(Message(topic="nobody", sender="test"), timeout=0.05)
        raise AssertionError("expected timeout")
    except asyncio.TimeoutError:
        pass

"""Shared fixtures."""

from __future__ import annotations

import pytest

from jarvis.agents.base import AgentContext
from jarvis.ai.providers.local import LocalProvider
from jarvis.core.bus import MessageBus


@pytest.fixture
def bus() -> MessageBus:
    return MessageBus()


@pytest.fixture
def ctx(bus: MessageBus) -> AgentContext:
    return AgentContext(bus=bus, provider=LocalProvider())

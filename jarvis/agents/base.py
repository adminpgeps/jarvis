"""Base agent classes.

Each agent owns:
- its own short-term memory (scratchpad),
- its own tools,
- its own reasoning loop (LLM-backed by default),
- its own asyncio task queue (agents work concurrently).

Agents communicate exclusively through the :class:`~jarvis.core.bus.MessageBus`
using the ``agent.<name>.task`` topic convention.
"""

from __future__ import annotations

import asyncio
import uuid
from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from jarvis.ai.base import AIProvider, ChatMessage
from jarvis.core.bus import Message, MessageBus
from jarvis.core.logging import get_logger


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Task(BaseModel):
    """A unit of work assigned to an agent."""

    id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    goal: str
    context: dict[str, Any] = Field(default_factory=dict)
    parent_id: str | None = None
    status: TaskStatus = TaskStatus.PENDING


class TaskResult(BaseModel):
    """Outcome of a task execution."""

    task_id: str
    agent: str
    status: TaskStatus
    output: str = ""
    data: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None


@dataclass
class Tool:
    """A callable capability an agent can use."""

    name: str
    description: str
    func: Callable[..., Awaitable[Any]]
    dangerous: bool = False


@dataclass
class AgentContext:
    """Shared services injected into every agent."""

    bus: MessageBus
    provider: AIProvider
    services: dict[str, Any] = field(default_factory=dict)


class Agent(ABC):
    """Base class for all JARVIS agents."""

    name: str = "agent"
    description: str = ""
    system_prompt: str = "You are a helpful specialized agent inside JARVIS AI."

    def __init__(self, ctx: AgentContext) -> None:
        self.ctx = ctx
        self.log = get_logger(f"agent.{self.name}")
        self.tools: dict[str, Tool] = {}
        self.scratchpad: list[str] = []
        self._queue: asyncio.Queue[Task] = asyncio.Queue()
        self._worker: asyncio.Task[None] | None = None
        self._register_tools()

    def _register_tools(self) -> None:  # noqa: B027
        """Override to register agent-specific tools."""

    def add_tool(self, tool: Tool) -> None:
        self.tools[tool.name] = tool

    # -- lifecycle ---------------------------------------------------------

    async def start(self) -> None:
        self.ctx.bus.subscribe(f"agent.{self.name}.task", self._on_task_message)
        self._worker = asyncio.create_task(self._run_queue(), name=f"agent-{self.name}")
        self.log.info("agent_started")

    async def stop(self) -> None:
        if self._worker:
            self._worker.cancel()
            self._worker = None
        self.log.info("agent_stopped")

    # -- messaging ---------------------------------------------------------

    async def _on_task_message(self, message: Message) -> None:
        task = Task(**message.payload["task"])
        result = await self.execute(task)
        await self.ctx.bus.publish(
            Message(
                topic=f"agent.{message.sender}.result",
                sender=self.name,
                reply_to=message.id,
                payload={"result": result.model_dump()},
            )
        )

    async def submit(self, task: Task) -> None:
        await self._queue.put(task)

    async def _run_queue(self) -> None:
        while True:
            task = await self._queue.get()
            try:
                await self.execute(task)
            except Exception:
                self.log.exception("task_failed", task_id=task.id)
            finally:
                self._queue.task_done()

    # -- reasoning ---------------------------------------------------------

    async def think(self, prompt: str, history: list[ChatMessage] | None = None) -> str:
        """Run the agent's reasoning model with its system prompt."""
        messages = [ChatMessage(role="system", content=self.system_prompt)]
        if history:
            messages.extend(history)
        messages.append(ChatMessage(role="user", content=prompt))
        response = await self.ctx.provider.chat(messages)
        self.scratchpad.append(response.content)
        return response.content

    @abstractmethod
    async def execute(self, task: Task) -> TaskResult:
        """Execute a task and return the result."""


class LLMAgent(Agent):
    """An agent whose execution is a single reasoning pass over its prompt."""

    async def execute(self, task: Task) -> TaskResult:
        task.status = TaskStatus.RUNNING
        try:
            output = await self.think(task.goal)
            task.status = TaskStatus.DONE
            return TaskResult(
                task_id=task.id, agent=self.name, status=TaskStatus.DONE, output=output
            )
        except Exception as exc:
            task.status = TaskStatus.FAILED
            self.log.exception("execute_failed", task_id=task.id)
            return TaskResult(
                task_id=task.id, agent=self.name, status=TaskStatus.FAILED, error=str(exc)
            )

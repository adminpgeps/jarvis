"""The JARVIS kernel: builds and connects every subsystem.

The kernel is the single composition root. The GUI, API server, and CLI all
talk to the kernel; the kernel talks to agents via the message bus.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

from jarvis.agents.base import AgentContext, Task, TaskResult
from jarvis.agents.coding import CodingAgent
from jarvis.agents.files import FileAgent
from jarvis.agents.master import MasterAgent
from jarvis.agents.pc_control import PCControlAgent
from jarvis.agents.planner import PlannerAgent
from jarvis.agents.registry import AgentRegistry
from jarvis.agents.roles import ROLE_AGENTS
from jarvis.agents.system_monitor import SystemMonitorAgent
from jarvis.agents.terminal import TerminalAgent
from jarvis.ai.base import ChatMessage
from jarvis.ai.factory import create_provider
from jarvis.automation.engine import AutomationEngine
from jarvis.computer_control.controller import ComputerController
from jarvis.core.bus import Message, MessageBus
from jarvis.core.config import Settings, get_settings
from jarvis.core.logging import get_logger, setup_logging
from jarvis.database.cache import JSONCache
from jarvis.database.sqlite import SQLiteStore
from jarvis.memory.manager import MemoryManager
from jarvis.memory.semantic import SemanticMemory
from jarvis.plugins.manager import PluginManager
from jarvis.security.audit import AuditLog
from jarvis.security.permissions import PermissionManager

log = get_logger("kernel")

SYSTEM_PROMPT = (
    "You are JARVIS, a capable AI desktop assistant. You are concise, "
    "helpful, and proactive. You can control the computer, write code, "
    "automate tasks, and manage projects through your agents."
)


class Kernel:
    """Composition root and main entry point for all JARVIS functionality."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.settings.ensure_dirs()
        setup_logging(self.settings.log_dir, self.settings.log_level)

        self.bus = MessageBus()
        self.provider = create_provider(self.settings.ai)
        self.audit = AuditLog(self.settings.data_dir / "audit.jsonl")
        self.permissions = PermissionManager(self.audit, sandbox=self.settings.sandbox_mode)
        self.computer = ComputerController(self.permissions)
        self.store = SQLiteStore(self.settings.db_path)
        self.cache = JSONCache(self.settings.cache_dir)
        self.memory = MemoryManager(self.store, SemanticMemory(self.settings.vector_dir))
        self.plugins = PluginManager(
            self.settings.plugin_dir, context={"kernel": self, "bus": self.bus}
        )
        self.automation = AutomationEngine(self._run_agent_action)

        ctx = AgentContext(
            bus=self.bus,
            provider=self.provider,
            services={
                "permissions": self.permissions,
                "computer": self.computer,
                "memory": self.memory,
                "plugins": self.plugins,
            },
        )
        self.agents = AgentRegistry(ctx)
        for agent_cls in ROLE_AGENTS:
            self.agents.register(agent_cls)
        for agent_cls in (
            PlannerAgent,
            CodingAgent,
            TerminalAgent,
            FileAgent,
            SystemMonitorAgent,
            PCControlAgent,
        ):
            self.agents.register(agent_cls)
        self.master = MasterAgent(ctx, self.agents)
        self.agents._agents[self.master.name] = self.master  # register instance

        self.conversation_id = self.memory.new_conversation("Session")
        self._started = False

    # -- lifecycle ---------------------------------------------------------------

    async def start(self) -> None:
        if self._started:
            return
        await self.agents.start_all()
        try:
            await self.plugins.load_builtin(["weather"])
            await self.plugins.load_from_dir()
        except Exception:
            log.exception("plugin_load_failed")
        self._started = True
        log.info("kernel_started", agents=len(self.agents.names))

    async def stop(self) -> None:
        self.automation.shutdown()
        await self.agents.stop_all()
        self.store.close()
        self._started = False

    # -- user-facing entry points ---------------------------------------------------

    async def chat(self, prompt: str) -> str:
        """Single-agent conversational reply (fast path)."""
        self.memory.remember_message(self.conversation_id, "user", prompt)
        history = [
            ChatMessage(role=m["role"], content=m["content"])
            for m in self.memory.conversation(self.conversation_id)[-20:]
        ]
        messages = [ChatMessage(role="system", content=SYSTEM_PROMPT), *history]
        response = await self.provider.chat(messages)
        self.memory.remember_message(self.conversation_id, "assistant", response.content)
        return response.content

    async def chat_stream(self, prompt: str) -> AsyncIterator[str]:
        """Streaming conversational reply."""
        self.memory.remember_message(self.conversation_id, "user", prompt)
        history = [
            ChatMessage(role=m["role"], content=m["content"])
            for m in self.memory.conversation(self.conversation_id)[-20:]
        ]
        messages = [ChatMessage(role="system", content=SYSTEM_PROMPT), *history]
        parts: list[str] = []
        async for token in self.provider.stream(messages):
            parts.append(token)
            yield token
        self.memory.remember_message(self.conversation_id, "assistant", "".join(parts))

    async def run_goal(self, goal: str) -> TaskResult:
        """Full multi-agent pipeline: Master -> Planner -> agents -> combined."""
        task = Task(goal=goal)
        result = await self.master.execute(task)
        self.store.save_task(task.id, goal, "master", result.status.value, result.output)
        return result

    async def _run_agent_action(self, agent: str, goal: str, args: dict) -> str:
        response = await self.bus.request(
            Message(
                topic=f"agent.{agent}.task",
                sender="automation",
                payload={"task": Task(goal=goal, context=args).model_dump()},
            )
        )
        return TaskResult.model_validate(response.payload["result"]).output

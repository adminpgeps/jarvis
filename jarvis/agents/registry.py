"""Registry that owns agent instances and their lifecycles."""

from __future__ import annotations

from jarvis.agents.base import Agent, AgentContext
from jarvis.core.logging import get_logger

log = get_logger("agents.registry")


class AgentRegistry:
    """Creates, starts, stops, and looks up agents."""

    def __init__(self, ctx: AgentContext) -> None:
        self._ctx = ctx
        self._agents: dict[str, Agent] = {}

    def register(self, agent_cls: type[Agent]) -> Agent:
        agent = agent_cls(self._ctx)
        self._agents[agent.name] = agent
        return agent

    def get(self, name: str) -> Agent:
        if name not in self._agents:
            raise KeyError(f"Unknown agent: {name}")
        return self._agents[name]

    @property
    def names(self) -> list[str]:
        return sorted(self._agents)

    def describe(self) -> dict[str, str]:
        return {a.name: a.description for a in self._agents.values()}

    async def start_all(self) -> None:
        for agent in self._agents.values():
            await agent.start()
        log.info("agents_started", count=len(self._agents))

    async def stop_all(self) -> None:
        for agent in self._agents.values():
            await agent.stop()

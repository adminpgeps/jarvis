"""Agent framework tests using the offline LocalProvider."""

from __future__ import annotations

from jarvis.agents.base import AgentContext, Task, TaskStatus
from jarvis.agents.planner import PlannerAgent
from jarvis.agents.roles import ReasoningAgent
from jarvis.ai.providers.local import LocalProvider
from jarvis.core.bus import Message, MessageBus


async def test_llm_agent_executes(ctx: AgentContext) -> None:
    agent = ReasoningAgent(ctx)
    result = await agent.execute(Task(goal="hello"))
    assert result.status == TaskStatus.DONE
    assert "hello" in result.output


async def test_agent_bus_roundtrip(bus: MessageBus) -> None:
    ctx = AgentContext(bus=bus, provider=LocalProvider())
    agent = ReasoningAgent(ctx)
    await agent.start()
    try:
        reply = await bus.request(
            Message(
                topic="agent.reasoning.task",
                sender="test",
                payload={"task": Task(goal="ping").model_dump()},
            ),
            timeout=5.0,
        )
        assert reply.payload["result"]["status"] == "done"
    finally:
        await agent.stop()


async def test_planner_parses_json(bus: MessageBus) -> None:
    plan_json = (
        '{"subtasks": [{"agent": "coding", "goal": "write code", "depends_on": []},'
        ' {"agent": "documentation", "goal": "write docs", "depends_on": [0]}]}'
    )
    ctx = AgentContext(bus=bus, provider=LocalProvider(lambda _messages: plan_json))
    planner = PlannerAgent(ctx)
    plan = await planner.plan("build a tool", {"coding": "codes", "documentation": "docs"})
    assert len(plan.subtasks) == 2
    assert plan.subtasks[1].depends_on == [0]


async def test_planner_fallback_on_bad_json(bus: MessageBus) -> None:
    ctx = AgentContext(bus=bus, provider=LocalProvider(lambda _messages: "no json here"))
    planner = PlannerAgent(ctx)
    plan = await planner.plan("goal", {})
    assert len(plan.subtasks) == 1
    assert plan.subtasks[0].agent == "reasoning"

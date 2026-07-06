"""Automation engine tests."""

from __future__ import annotations

from jarvis.automation.engine import AutomationEngine
from jarvis.automation.workflow import Action, Trigger, TriggerType, Workflow


async def test_manual_workflow_runs_actions() -> None:
    calls: list[tuple[str, str]] = []

    async def runner(agent: str, goal: str, _args: dict) -> str:
        calls.append((agent, goal))
        return f"{agent} done"

    engine = AutomationEngine(runner)
    workflow = Workflow(
        name="morning",
        actions=[
            Action(agent="pc_control", goal="open spotify"),
            Action(agent="web", goal="check github notifications"),
            Action(agent="project_manager", goal="summarize today's tasks"),
        ],
    )
    engine.register(workflow)
    outputs = await engine.run(workflow.id)
    assert len(outputs) == 3
    assert calls[0] == ("pc_control", "open spotify")
    engine.shutdown()


async def test_event_trigger() -> None:
    fired: list[str] = []

    async def runner(agent: str, goal: str, _args: dict) -> str:
        fired.append(goal)
        return "ok"

    engine = AutomationEngine(runner)
    engine.register(
        Workflow(
            name="on vscode",
            trigger=Trigger(type=TriggerType.APP_LAUNCH, event="vscode"),
            actions=[Action(agent="terminal", goal="start ollama")],
        )
    )
    await engine.fire_event("vscode")
    await engine.fire_event("other-app")
    assert fired == ["start ollama"]
    engine.shutdown()


async def test_errors_do_not_stop_workflow() -> None:
    async def runner(agent: str, _goal: str, _args: dict) -> str:
        if agent == "bad":
            raise RuntimeError("boom")
        return "ok"

    engine = AutomationEngine(runner)
    workflow = Workflow(
        name="mixed",
        actions=[Action(agent="bad", goal="fail"), Action(agent="good", goal="succeed")],
    )
    engine.register(workflow)
    outputs = await engine.run(workflow.id)
    assert outputs[0].startswith("[error]")
    assert outputs[1] == "ok"
    engine.shutdown()

"""Automation engine: registers workflows, fires triggers, runs actions.

Scheduled workflows run on asyncio timers; event workflows are fired via
:meth:`AutomationEngine.fire_event`. Each action dispatches a task to the
named agent through the message bus.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable

from jarvis.automation.workflow import TriggerType, Workflow
from jarvis.core.logging import get_logger

log = get_logger("automation")

ActionRunner = Callable[[str, str, dict], Awaitable[str]]


class AutomationEngine:
    """Manages workflows and their triggers."""

    def __init__(self, action_runner: ActionRunner) -> None:
        self._run_action = action_runner
        self._workflows: dict[str, Workflow] = {}
        self._timers: dict[str, asyncio.Task[None]] = {}

    def register(self, workflow: Workflow) -> None:
        self._workflows[workflow.id] = workflow
        if workflow.enabled and workflow.trigger.type == TriggerType.SCHEDULE:
            self._start_timer(workflow)

    def list_workflows(self) -> list[Workflow]:
        return list(self._workflows.values())

    def remove(self, workflow_id: str) -> None:
        self._workflows.pop(workflow_id, None)
        timer = self._timers.pop(workflow_id, None)
        if timer:
            timer.cancel()

    def _start_timer(self, workflow: Workflow) -> None:
        interval = workflow.trigger.interval_seconds or 3600.0

        async def loop() -> None:
            while True:
                await asyncio.sleep(interval)
                await self.run(workflow.id)

        self._timers[workflow.id] = asyncio.create_task(loop(), name=f"wf-{workflow.name}")

    async def fire_event(self, event: str) -> None:
        """Trigger all event/app-launch workflows matching ``event``."""
        for wf in self._workflows.values():
            if (
                wf.enabled
                and wf.trigger.type in (TriggerType.EVENT, TriggerType.APP_LAUNCH)
                and wf.trigger.event == event
            ):
                await self.run(wf.id)

    async def run(self, workflow_id: str) -> list[str]:
        """Run all actions in a workflow sequentially and return outputs."""
        workflow = self._workflows[workflow_id]
        log.info("workflow_run", name=workflow.name)
        outputs: list[str] = []
        for action in workflow.actions:
            try:
                outputs.append(await self._run_action(action.agent, action.goal, action.args))
            except Exception as exc:  # keep running remaining actions
                log.exception("action_failed", agent=action.agent)
                outputs.append(f"[error] {exc}")
        return outputs

    def shutdown(self) -> None:
        for timer in self._timers.values():
            timer.cancel()
        self._timers.clear()

"""Master agent: orchestrates the multi-agent pipeline.

Flow: Master -> Planner -> subtasks -> assigned agents (run concurrently per
dependency level) -> Master combines results into a final answer.
"""

from __future__ import annotations

import asyncio

from jarvis.agents.base import Agent, Task, TaskResult, TaskStatus
from jarvis.agents.planner import Plan
from jarvis.agents.registry import AgentRegistry
from jarvis.core.bus import Message


class MasterAgent(Agent):
    name = "master"
    description = "Top-level orchestrator that delegates work and combines results."
    system_prompt = (
        "You are JARVIS, the master orchestrator. Combine the subtask results "
        "below into one clear, helpful final answer for the user. Be concise."
    )

    def __init__(self, ctx, registry: AgentRegistry) -> None:  # noqa: ANN001
        super().__init__(ctx)
        self.registry = registry

    async def execute(self, task: Task) -> TaskResult:
        task.status = TaskStatus.RUNNING
        try:
            plan = await self._plan(task)
            results = await self._run_plan(task, plan)
            final = await self._combine(task.goal, results)
            return TaskResult(
                task_id=task.id,
                agent=self.name,
                status=TaskStatus.DONE,
                output=final,
                data={"subtask_results": [r.model_dump() for r in results]},
            )
        except Exception as exc:
            self.log.exception("orchestration_failed", task_id=task.id)
            return TaskResult(
                task_id=task.id, agent=self.name, status=TaskStatus.FAILED, error=str(exc)
            )

    async def _plan(self, task: Task) -> Plan:
        response = await self.ctx.bus.request(
            Message(
                topic="agent.planner.task",
                sender=self.name,
                payload={
                    "task": Task(
                        goal=task.goal,
                        parent_id=task.id,
                        context={"agents": self.registry.describe()},
                    ).model_dump()
                },
            )
        )
        return Plan.model_validate(response.payload["result"]["data"]["plan"])

    async def _run_plan(self, task: Task, plan: Plan) -> list[TaskResult]:
        results: list[TaskResult] = [None] * len(plan.subtasks)  # type: ignore[list-item]
        done: set[int] = set()
        while len(done) < len(plan.subtasks):
            ready = [
                i
                for i, sub in enumerate(plan.subtasks)
                if i not in done and all(dep in done for dep in sub.depends_on)
            ]
            if not ready:  # circular dependencies; run whatever is left
                ready = [i for i in range(len(plan.subtasks)) if i not in done]
            batch = await asyncio.gather(
                *(
                    self._dispatch(task, plan.subtasks[i].agent, plan.subtasks[i].goal, results)
                    for i in ready
                )
            )
            for i, result in zip(ready, batch, strict=True):
                results[i] = result
                done.add(i)
        return [r for r in results if r is not None]

    async def _dispatch(
        self, parent: Task, agent_name: str, goal: str, prior: list[TaskResult | None]
    ) -> TaskResult:
        if agent_name not in self.registry.names:
            agent_name = "reasoning"
        context_notes = "\n".join(
            f"[{r.agent}] {r.output}" for r in prior if r is not None and r.output
        )
        goal_with_context = (
            f"{goal}\n\nContext from earlier steps:\n{context_notes}" if context_notes else goal
        )
        response = await self.ctx.bus.request(
            Message(
                topic=f"agent.{agent_name}.task",
                sender=self.name,
                payload={"task": Task(goal=goal_with_context, parent_id=parent.id).model_dump()},
            )
        )
        return TaskResult.model_validate(response.payload["result"])

    async def _combine(self, goal: str, results: list[TaskResult]) -> str:
        summary = "\n\n".join(f"## {r.agent}\n{r.output or r.error or ''}" for r in results)
        return await self.think(f"User goal: {goal}\n\nSubtask results:\n{summary}")

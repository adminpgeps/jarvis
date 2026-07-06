"""Planner agent: decomposes a goal into subtasks assigned to other agents."""

from __future__ import annotations

import json
import re

from pydantic import BaseModel, Field

from jarvis.agents.base import Agent, Task, TaskResult, TaskStatus


class SubTask(BaseModel):
    """A planned unit of work assigned to a named agent."""

    agent: str
    goal: str
    depends_on: list[int] = Field(default_factory=list)


class Plan(BaseModel):
    """An ordered list of subtasks."""

    subtasks: list[SubTask] = Field(default_factory=list)


class PlannerAgent(Agent):
    name = "planner"
    description = "Decomposes goals into subtasks and assigns them to agents."
    system_prompt = (
        "You are the Planner agent of JARVIS AI. Given a goal and a list of "
        "available agents, decompose the goal into the smallest reasonable set "
        "of subtasks. Respond ONLY with JSON of the form: "
        '{"subtasks": [{"agent": "<agent name>", "goal": "<subtask>", '
        '"depends_on": [<indexes of prerequisite subtasks>]}]}'
    )

    async def plan(self, goal: str, agents: dict[str, str]) -> Plan:
        agent_list = "\n".join(f"- {name}: {desc}" for name, desc in agents.items())
        raw = await self.think(f"Goal: {goal}\n\nAvailable agents:\n{agent_list}")
        return self._parse(raw)

    @staticmethod
    def _parse(raw: str) -> Plan:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if not match:
            return Plan(subtasks=[SubTask(agent="reasoning", goal=raw.strip())])
        try:
            return Plan.model_validate(json.loads(match.group(0)))
        except (json.JSONDecodeError, ValueError):
            return Plan(subtasks=[SubTask(agent="reasoning", goal=raw.strip())])

    async def execute(self, task: Task) -> TaskResult:
        agents = task.context.get("agents", {})
        plan = await self.plan(task.goal, agents)
        return TaskResult(
            task_id=task.id,
            agent=self.name,
            status=TaskStatus.DONE,
            output=f"Planned {len(plan.subtasks)} subtasks.",
            data={"plan": plan.model_dump()},
        )

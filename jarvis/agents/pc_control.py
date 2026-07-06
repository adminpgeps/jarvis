"""PC Control agent: bridges natural language to computer_control actions."""

from __future__ import annotations

from jarvis.agents.base import LLMAgent, Task, TaskResult, TaskStatus, Tool
from jarvis.computer_control.controller import ComputerController


class PCControlAgent(LLMAgent):
    name = "pc_control"
    description = (
        "Controls the computer: apps, windows, mouse, keyboard, clipboard, "
        "screenshots, volume, power, and system settings (with confirmation)."
    )
    system_prompt = (
        "You are the PC Control agent of JARVIS AI. Translate user intents "
        "into concrete computer-control actions. Always describe what you are "
        "about to do, and require confirmation for sensitive actions."
    )

    def _register_tools(self) -> None:
        controller: ComputerController | None = self.ctx.services.get("computer")
        if controller is None:
            return
        for action in controller.actions():
            self.add_tool(
                Tool(action.name, action.description, action.func, dangerous=action.dangerous)
            )

    async def execute(self, task: Task) -> TaskResult:
        action = task.context.get("action")
        if action and action in self.tools:
            try:
                output = await self.tools[action].func(**task.context.get("args", {}))
                return TaskResult(
                    task_id=task.id, agent=self.name, status=TaskStatus.DONE, output=str(output)
                )
            except Exception as exc:
                return TaskResult(
                    task_id=task.id, agent=self.name, status=TaskStatus.FAILED, error=str(exc)
                )
        return await super().execute(task)

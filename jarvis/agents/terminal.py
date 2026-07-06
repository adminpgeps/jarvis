"""Terminal agent: runs shell commands with confirmation for destructive ones."""

from __future__ import annotations

import asyncio
import re

from jarvis.agents.base import LLMAgent, Task, TaskResult, TaskStatus, Tool
from jarvis.security.permissions import ActionCategory, PermissionManager

_DESTRUCTIVE = re.compile(
    r"\b(rm|rmdir|del|erase|format|mkfs|dd|shutdown|reboot|diskpart|reg\s+delete|"
    r"taskkill|kill|killall|rd\s+/s)\b",
    re.IGNORECASE,
)


def is_destructive(command: str) -> bool:
    """Heuristic check for commands that require confirmation."""
    return bool(_DESTRUCTIVE.search(command))


class TerminalAgent(LLMAgent):
    name = "terminal"
    description = "Runs shell commands, reads output, and explains/debug results."
    system_prompt = (
        "You are the Terminal agent of JARVIS AI. Explain command output "
        "clearly and suggest next steps. Never suggest destructive commands "
        "without warning about their effects."
    )

    def _register_tools(self) -> None:
        self.add_tool(Tool("run", "Run a shell command.", self.run, dangerous=True))

    async def run(self, command: str, timeout: float = 120.0, cwd: str | None = None) -> str:
        permissions: PermissionManager | None = self.ctx.services.get("permissions")
        if permissions is not None and is_destructive(command):
            await permissions.require(
                ActionCategory.DESTRUCTIVE_COMMAND, f"Run destructive command: {command}"
            )
        proc = await asyncio.create_subprocess_shell(
            command,
            cwd=cwd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        out, _ = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        return out.decode(errors="replace")

    async def execute(self, task: Task) -> TaskResult:
        command = task.context.get("command")
        if not command:
            return await super().execute(task)
        try:
            output = await self.run(command, cwd=task.context.get("cwd"))
            return TaskResult(
                task_id=task.id, agent=self.name, status=TaskStatus.DONE, output=output
            )
        except Exception as exc:
            return TaskResult(
                task_id=task.id, agent=self.name, status=TaskStatus.FAILED, error=str(exc)
            )

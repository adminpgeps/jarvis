"""Coding agent: generates, explains, refactors, debugs, and runs code.

Supports Python, Java, C, C++, C#, Rust, Go, JavaScript, TypeScript, HTML,
CSS, PHP, SQL, Kotlin, Swift, and Dart at the reasoning level; execution
support depends on locally installed toolchains.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

from jarvis.agents.base import LLMAgent, Task, TaskResult, TaskStatus, Tool
from jarvis.security.permissions import ActionCategory, PermissionManager

SUPPORTED_LANGUAGES = [
    "python",
    "java",
    "c",
    "cpp",
    "csharp",
    "rust",
    "go",
    "javascript",
    "typescript",
    "html",
    "css",
    "php",
    "sql",
    "kotlin",
    "swift",
    "dart",
]


class CodingAgent(LLMAgent):
    name = "coding"
    description = (
        "Generates projects, explains/refactors/optimizes code, debugs errors, "
        "writes docs and README/UML, and integrates with git and the terminal."
    )
    system_prompt = (
        "You are the Coding agent of JARVIS AI, an expert software engineer in "
        f"{', '.join(SUPPORTED_LANGUAGES)}. Write clean, well-typed, idiomatic "
        "code. When debugging, find the root cause. When asked for projects, "
        "produce complete runnable file trees."
    )

    def _register_tools(self) -> None:
        self.add_tool(Tool("read_file", "Read a source file.", self.read_file))
        self.add_tool(Tool("write_file", "Write a source file.", self.write_file, dangerous=True))
        self.add_tool(Tool("run_python", "Run a Python script.", self.run_python, dangerous=True))
        self.add_tool(Tool("git", "Run a git command in a repo.", self.git, dangerous=True))

    @property
    def _permissions(self) -> PermissionManager | None:
        return self.ctx.services.get("permissions")

    async def _check(self, category: ActionCategory, description: str) -> None:
        if self._permissions is not None:
            await self._permissions.require(category, description)

    async def read_file(self, path: str) -> str:
        return Path(path).read_text(encoding="utf-8")

    async def write_file(self, path: str, content: str) -> str:
        await self._check(ActionCategory.FILE_WRITE, f"Write file {path}")
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return f"Wrote {len(content)} bytes to {path}"

    async def run_python(self, path: str, timeout: float = 60.0) -> str:
        await self._check(ActionCategory.RUN_PROGRAM, f"Run python {path}")
        proc = await asyncio.create_subprocess_exec(
            "python3",
            path,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        out, _ = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        return out.decode(errors="replace")

    async def git(self, repo: str, *args: str, timeout: float = 120.0) -> str:
        await self._check(ActionCategory.RUN_PROGRAM, f"git {' '.join(args)} in {repo}")
        proc = await asyncio.create_subprocess_exec(
            "git",
            "-C",
            repo,
            *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        out, _ = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        return out.decode(errors="replace")

    async def execute(self, task: Task) -> TaskResult:
        action = task.context.get("action")
        try:
            if action == "run_python":
                output = await self.run_python(task.context["path"])
                return TaskResult(
                    task_id=task.id, agent=self.name, status=TaskStatus.DONE, output=output
                )
            return await super().execute(task)
        except Exception as exc:
            return TaskResult(
                task_id=task.id, agent=self.name, status=TaskStatus.FAILED, error=str(exc)
            )

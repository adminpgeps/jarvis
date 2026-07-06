"""File agent: file and folder management with confirmation for deletion."""

from __future__ import annotations

import shutil
from pathlib import Path

from jarvis.agents.base import LLMAgent, Task, TaskResult, TaskStatus, Tool
from jarvis.security.permissions import ActionCategory, PermissionManager


class FileAgent(LLMAgent):
    name = "file"
    description = "Creates, moves, copies, renames, deletes, and lists files and folders."
    system_prompt = (
        "You are the File agent of JARVIS AI. Help the user organize and manage "
        "files. Always confirm before destructive operations."
    )

    def _register_tools(self) -> None:
        self.add_tool(Tool("list_dir", "List a directory.", self.list_dir))
        self.add_tool(Tool("create_folder", "Create a folder.", self.create_folder))
        self.add_tool(Tool("copy", "Copy a file or folder.", self.copy))
        self.add_tool(Tool("move", "Move/rename a file or folder.", self.move, dangerous=True))
        self.add_tool(Tool("delete", "Delete a file or folder.", self.delete, dangerous=True))

    @property
    def _permissions(self) -> PermissionManager | None:
        return self.ctx.services.get("permissions")

    async def list_dir(self, path: str) -> list[str]:
        return sorted(p.name + ("/" if p.is_dir() else "") for p in Path(path).iterdir())

    async def create_folder(self, path: str) -> str:
        Path(path).mkdir(parents=True, exist_ok=True)
        return f"Created {path}"

    async def copy(self, src: str, dst: str) -> str:
        source = Path(src)
        if source.is_dir():
            shutil.copytree(src, dst)
        else:
            shutil.copy2(src, dst)
        return f"Copied {src} -> {dst}"

    async def move(self, src: str, dst: str) -> str:
        if self._permissions is not None:
            await self._permissions.require(ActionCategory.FILE_WRITE, f"Move {src} -> {dst}")
        shutil.move(src, dst)
        return f"Moved {src} -> {dst}"

    async def delete(self, path: str) -> str:
        if self._permissions is not None:
            await self._permissions.require(ActionCategory.FILE_DELETE, f"Delete {path}")
        target = Path(path)
        if target.is_dir():
            shutil.rmtree(target)
        else:
            target.unlink()
        return f"Deleted {path}"

    async def execute(self, task: Task) -> TaskResult:
        action = task.context.get("action")
        if action not in self.tools:
            return await super().execute(task)
        try:
            args = task.context.get("args", {})
            output = await self.tools[action].func(**args)
            return TaskResult(
                task_id=task.id, agent=self.name, status=TaskStatus.DONE, output=str(output)
            )
        except Exception as exc:
            return TaskResult(
                task_id=task.id, agent=self.name, status=TaskStatus.FAILED, error=str(exc)
            )

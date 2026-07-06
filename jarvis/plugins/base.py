"""Plugin base classes.

A plugin exposes commands, and optionally agents, tools, and UI panels. Each
plugin declares a :class:`PluginManifest`. Plugins should use official APIs of
the services they integrate with (Discord, Slack, GitHub, Spotify, etc.).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, Field


class PluginManifest(BaseModel):
    """Metadata describing a plugin."""

    name: str
    version: str = "0.1.0"
    description: str = ""
    author: str = ""
    permissions: list[str] = Field(default_factory=list)


@dataclass
class PluginCommand:
    """A command a plugin exposes to the command palette / agents."""

    name: str
    description: str
    handler: Callable[..., Awaitable[Any]]


class Plugin(ABC):
    """Base class all plugins extend."""

    manifest: PluginManifest

    def __init__(self) -> None:
        self.commands: dict[str, PluginCommand] = {}
        self._context: dict[str, Any] = {}

    def add_command(self, command: PluginCommand) -> None:
        self.commands[command.name] = command

    @abstractmethod
    async def setup(self, context: dict[str, Any]) -> None:
        """Initialize the plugin; register commands, agents, and tools here."""

    async def teardown(self) -> None:  # noqa: B027
        """Clean up resources when the plugin is unloaded."""

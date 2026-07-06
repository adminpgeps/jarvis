"""Plugin system: hot-swappable plugins exposing commands, agents, tools, and UI."""

from jarvis.plugins.base import Plugin, PluginCommand, PluginManifest
from jarvis.plugins.manager import PluginManager

__all__ = ["Plugin", "PluginCommand", "PluginManager", "PluginManifest"]

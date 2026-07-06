"""Plugin manager: discovery, loading, hot-reload, and command dispatch.

Plugins are Python modules under the plugin directory (or the built-in
package) that expose a top-level ``PLUGIN`` instance or ``create_plugin()``
factory returning a :class:`Plugin`.
"""

from __future__ import annotations

import importlib
import importlib.util
import sys
from pathlib import Path
from typing import Any

from jarvis.core.errors import PluginError
from jarvis.core.logging import get_logger
from jarvis.plugins.base import Plugin

log = get_logger("plugins")


class PluginManager:
    """Loads and manages the lifecycle of plugins."""

    def __init__(self, plugin_dir: Path, context: dict[str, Any] | None = None) -> None:
        self._plugin_dir = plugin_dir
        self._plugin_dir.mkdir(parents=True, exist_ok=True)
        self._context = context or {}
        self._plugins: dict[str, Plugin] = {}

    @property
    def plugins(self) -> dict[str, Plugin]:
        return dict(self._plugins)

    async def load_builtin(self, module_names: list[str]) -> None:
        for name in module_names:
            module = importlib.import_module(f"jarvis.plugins.builtin.{name}")
            await self._activate(self._instantiate(module))

    async def load_from_dir(self) -> None:
        for path in self._plugin_dir.glob("*.py"):
            if path.stem.startswith("_"):
                continue
            await self.load_file(path)

    async def load_file(self, path: Path) -> None:
        spec = importlib.util.spec_from_file_location(f"jarvis_plugin_{path.stem}", path)
        if spec is None or spec.loader is None:
            raise PluginError(f"Cannot load plugin: {path}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        await self._activate(self._instantiate(module))

    @staticmethod
    def _instantiate(module: Any) -> Plugin:
        if hasattr(module, "PLUGIN"):
            return module.PLUGIN
        if hasattr(module, "create_plugin"):
            return module.create_plugin()
        raise PluginError(f"Module {module.__name__} exposes no PLUGIN or create_plugin().")

    async def _activate(self, plugin: Plugin) -> None:
        await plugin.setup(self._context)
        self._plugins[plugin.manifest.name] = plugin
        log.info("plugin_loaded", name=plugin.manifest.name, version=plugin.manifest.version)

    async def unload(self, name: str) -> None:
        plugin = self._plugins.pop(name, None)
        if plugin:
            await plugin.teardown()
            log.info("plugin_unloaded", name=name)

    async def reload(self, name: str, path: Path) -> None:
        await self.unload(name)
        await self.load_file(path)

    def commands(self) -> dict[str, str]:
        result: dict[str, str] = {}
        for plugin in self._plugins.values():
            for cmd in plugin.commands.values():
                result[f"{plugin.manifest.name}.{cmd.name}"] = cmd.description
        return result

    async def run_command(self, qualified_name: str, **kwargs: Any) -> Any:
        plugin_name, _, cmd_name = qualified_name.partition(".")
        plugin = self._plugins.get(plugin_name)
        if not plugin or cmd_name not in plugin.commands:
            raise PluginError(f"Unknown command: {qualified_name}")
        return await plugin.commands[cmd_name].handler(**kwargs)

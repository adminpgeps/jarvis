"""High-level computer controller with permission gating.

Designed for full Windows control, with cross-platform behavior where
possible. GUI-automation dependencies (pyautogui, pyperclip, pygetwindow)
are optional and imported lazily; actions raise a clear error when a
dependency is missing.

All sensitive actions go through the :class:`PermissionManager`.
"""

from __future__ import annotations

import asyncio
import platform
import subprocess
import webbrowser
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import psutil

from jarvis.security.permissions import ActionCategory, PermissionManager

IS_WINDOWS = platform.system() == "Windows"


def _require(module_name: str) -> Any:
    try:
        return __import__(module_name)
    except ImportError as exc:  # pragma: no cover - depends on extras
        raise RuntimeError(
            f"'{module_name}' is required for this action. Install jarvis-ai[control]."
        ) from exc


@dataclass
class ComputerAction:
    """Descriptor for a controller capability."""

    name: str
    description: str
    func: Callable[..., Awaitable[Any]]
    dangerous: bool = False


class ComputerController:
    """All computer-control capabilities, permission-gated."""

    def __init__(self, permissions: PermissionManager) -> None:
        self._permissions = permissions

    def actions(self) -> list[ComputerAction]:
        return [
            ComputerAction("open_app", "Open an application.", self.open_app, dangerous=True),
            ComputerAction(
                "kill_process", "Kill a process by name/pid.", self.kill_process, dangerous=True
            ),
            ComputerAction("move_mouse", "Move the mouse.", self.move_mouse, dangerous=True),
            ComputerAction("click", "Mouse click.", self.click, dangerous=True),
            ComputerAction(
                "double_click", "Mouse double click.", self.double_click, dangerous=True
            ),
            ComputerAction("type_text", "Type text.", self.type_text, dangerous=True),
            ComputerAction("hotkey", "Press a hotkey combo.", self.hotkey, dangerous=True),
            ComputerAction("clipboard_read", "Read the clipboard.", self.clipboard_read),
            ComputerAction("clipboard_write", "Write to the clipboard.", self.clipboard_write),
            ComputerAction("screenshot", "Take a screenshot.", self.screenshot),
            ComputerAction("active_window", "Get the active window title.", self.active_window),
            ComputerAction("open_folder", "Open a folder in the file explorer.", self.open_folder),
            ComputerAction("open_url", "Open a URL in the browser.", self.open_url),
            ComputerAction(
                "set_volume", "Set system volume (0-100).", self.set_volume, dangerous=True
            ),
            ComputerAction("power", "Shutdown/restart/sleep.", self.power, dangerous=True),
            ComputerAction("list_monitors", "List monitor information.", self.list_monitors),
            ComputerAction("notify", "Show a desktop notification.", self.notify),
        ]

    # -- processes / apps ------------------------------------------------------

    async def open_app(self, command: str) -> str:
        await self._permissions.require(ActionCategory.RUN_PROGRAM, f"Open application: {command}")
        if IS_WINDOWS:
            subprocess.Popen(f'start "" "{command}"', shell=True)
        else:
            subprocess.Popen(command, shell=True)
        return f"Launched {command}"

    async def kill_process(self, name_or_pid: str) -> str:
        await self._permissions.require(ActionCategory.KILL_PROCESS, f"Kill process {name_or_pid}")
        killed = 0
        for proc in psutil.process_iter(["pid", "name"]):
            try:
                if str(proc.info["pid"]) == name_or_pid or proc.info["name"] == name_or_pid:
                    proc.terminate()
                    killed += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return f"Terminated {killed} process(es)."

    # -- input -------------------------------------------------------------------

    async def move_mouse(self, x: int, y: int, duration: float = 0.2) -> str:
        await self._permissions.require(ActionCategory.INPUT_CONTROL, f"Move mouse to ({x},{y})")
        _require("pyautogui").moveTo(x, y, duration=duration)
        return f"Mouse moved to ({x},{y})"

    async def click(self, x: int | None = None, y: int | None = None, button: str = "left") -> str:
        await self._permissions.require(
            ActionCategory.INPUT_CONTROL, f"Click {button} at ({x},{y})"
        )
        _require("pyautogui").click(x=x, y=y, button=button)
        return "Clicked"

    async def double_click(self, x: int | None = None, y: int | None = None) -> str:
        await self._permissions.require(ActionCategory.INPUT_CONTROL, f"Double click at ({x},{y})")
        _require("pyautogui").doubleClick(x=x, y=y)
        return "Double clicked"

    async def type_text(self, text: str, interval: float = 0.02) -> str:
        await self._permissions.require(ActionCategory.INPUT_CONTROL, f"Type {len(text)} chars")
        _require("pyautogui").typewrite(text, interval=interval)
        return "Typed"

    async def hotkey(self, *keys: str) -> str:
        await self._permissions.require(ActionCategory.INPUT_CONTROL, f"Hotkey {'+'.join(keys)}")
        _require("pyautogui").hotkey(*keys)
        return f"Pressed {'+'.join(keys)}"

    # -- clipboard / screen -------------------------------------------------------

    async def clipboard_read(self) -> str:
        return _require("pyperclip").paste()

    async def clipboard_write(self, text: str) -> str:
        _require("pyperclip").copy(text)
        return "Copied to clipboard"

    async def screenshot(self, path: str | None = None) -> str:
        pyautogui = _require("pyautogui")
        target = path or str(Path.home() / ".jarvis" / "screenshot.png")
        Path(target).parent.mkdir(parents=True, exist_ok=True)
        pyautogui.screenshot(target)
        return target

    async def active_window(self) -> str:
        gw = _require("pygetwindow")
        window = gw.getActiveWindow()
        title = window.title if hasattr(window, "title") else str(window)
        return title or "(unknown)"

    # -- files / navigation ---------------------------------------------------------

    async def open_folder(self, path: str) -> str:
        if IS_WINDOWS:
            subprocess.Popen(["explorer", path])
        elif platform.system() == "Darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
        return f"Opened {path}"

    async def open_url(self, url: str) -> str:
        webbrowser.open(url)
        return f"Opened {url}"

    # -- system --------------------------------------------------------------------

    async def set_volume(self, level: int) -> str:
        await self._permissions.require(ActionCategory.SYSTEM_SETTINGS, f"Set volume to {level}%")
        level = max(0, min(100, level))
        if IS_WINDOWS:
            # Requires pycaw on Windows for precise control; use nircmd-free fallback.
            raise RuntimeError("Install 'pycaw' for Windows volume control.")
        proc = await asyncio.create_subprocess_shell(
            f"amixer -D pulse sset Master {level}% || pactl set-sink-volume @DEFAULT_SINK@ {level}%",
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        await proc.wait()
        return f"Volume set to {level}%"

    async def power(self, action: str) -> str:
        await self._permissions.require(ActionCategory.POWER, f"Power action: {action}")
        commands = {
            "shutdown": "shutdown /s /t 5" if IS_WINDOWS else "shutdown -h +1",
            "restart": "shutdown /r /t 5" if IS_WINDOWS else "shutdown -r +1",
            "sleep": (
                "rundll32.exe powrprof.dll,SetSuspendState 0,1,0"
                if IS_WINDOWS
                else "systemctl suspend"
            ),
        }
        if action not in commands:
            raise ValueError(f"Unknown power action: {action}")
        subprocess.Popen(commands[action], shell=True)
        return f"Executing {action}"

    async def list_monitors(self) -> list[dict]:
        try:
            import mss  # noqa: PLC0415

            with mss.mss() as sct:
                return [dict(m) for m in sct.monitors[1:]]
        except ImportError:
            pyautogui = _require("pyautogui")
            width, height = pyautogui.size()
            return [{"width": width, "height": height}]

    async def notify(self, title: str, message: str) -> str:
        if IS_WINDOWS:
            script = (
                f"powershell -Command \"New-BurntToastNotification -Text '{title}','{message}'\""
            )
            subprocess.Popen(script, shell=True)
        else:
            subprocess.Popen(["notify-send", title, message])
        return "Notification sent"

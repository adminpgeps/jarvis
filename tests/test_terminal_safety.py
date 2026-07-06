"""Destructive command detection tests."""

from __future__ import annotations

from jarvis.agents.terminal import is_destructive


def test_destructive_commands_flagged() -> None:
    for command in (
        "rm -rf /",
        "del C:\\Windows\\System32",
        "shutdown -h now",
        "taskkill /F /IM chrome.exe",
        "format C:",
        "reg delete HKLM\\Software",
    ):
        assert is_destructive(command), command


def test_safe_commands_pass() -> None:
    for command in ("ls -la", "git status", "python --version", "echo hello", "dir"):
        assert not is_destructive(command), command

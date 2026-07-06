"""Permission system: every dangerous action must be approved by the user.

A UI (or CLI) registers an async ``approver`` callback; agents call
:meth:`PermissionManager.require` before performing sensitive actions. In
sandbox mode all dangerous actions are denied outright.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from enum import Enum

from jarvis.core.errors import PermissionDenied
from jarvis.core.logging import get_logger
from jarvis.security.audit import AuditLog

log = get_logger("security.permissions")

Approver = Callable[["ActionCategory", str], Awaitable[bool]]


class ActionCategory(str, Enum):
    FILE_WRITE = "file_write"
    FILE_DELETE = "file_delete"
    RUN_PROGRAM = "run_program"
    KILL_PROCESS = "kill_process"
    DESTRUCTIVE_COMMAND = "destructive_command"
    SYSTEM_SETTINGS = "system_settings"
    POWER = "power"
    NETWORK = "network"
    INPUT_CONTROL = "input_control"
    REGISTRY = "registry"
    SEND_MESSAGE = "send_message"


class PermissionManager:
    """Gatekeeper for sensitive actions."""

    def __init__(
        self,
        audit: AuditLog,
        approver: Approver | None = None,
        sandbox: bool = False,
    ) -> None:
        self._audit = audit
        self._approver = approver
        self._sandbox = sandbox
        self._always_allow: set[ActionCategory] = set()

    def set_approver(self, approver: Approver) -> None:
        self._approver = approver

    def allow_always(self, category: ActionCategory) -> None:
        """Whitelist a category for this session (user opt-in)."""
        self._always_allow.add(category)

    async def require(self, category: ActionCategory, description: str) -> None:
        """Raise :class:`PermissionDenied` unless the action is approved."""
        if self._sandbox:
            self._audit.record(category.value, description, allowed=False, reason="sandbox")
            raise PermissionDenied(f"Sandbox mode: {description}")
        if category in self._always_allow:
            self._audit.record(category.value, description, allowed=True, reason="always_allow")
            return
        if self._approver is None:
            self._audit.record(category.value, description, allowed=False, reason="no_approver")
            raise PermissionDenied(f"No approver configured for: {description}")
        allowed = await self._approver(category, description)
        self._audit.record(category.value, description, allowed=allowed, reason="user")
        if not allowed:
            raise PermissionDenied(f"User denied: {description}")

"""Permission system and audit log tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from jarvis.core.errors import PermissionDenied
from jarvis.security.audit import AuditLog
from jarvis.security.permissions import ActionCategory, PermissionManager


async def test_denied_without_approver(tmp_path: Path) -> None:
    manager = PermissionManager(AuditLog(tmp_path / "audit.jsonl"))
    with pytest.raises(PermissionDenied):
        await manager.require(ActionCategory.FILE_DELETE, "delete /tmp/x")


async def test_sandbox_denies_everything(tmp_path: Path) -> None:
    async def always_yes(_category, _description) -> bool:  # noqa: ANN001
        return True

    manager = PermissionManager(
        AuditLog(tmp_path / "audit.jsonl"), approver=always_yes, sandbox=True
    )
    with pytest.raises(PermissionDenied):
        await manager.require(ActionCategory.RUN_PROGRAM, "run app")


async def test_approver_flow_and_audit(tmp_path: Path) -> None:
    decisions = iter([True, False])

    async def approver(_category, _description) -> bool:  # noqa: ANN001
        return next(decisions)

    audit = AuditLog(tmp_path / "audit.jsonl")
    manager = PermissionManager(audit, approver=approver)
    await manager.require(ActionCategory.FILE_WRITE, "write file")  # allowed
    with pytest.raises(PermissionDenied):
        await manager.require(ActionCategory.FILE_DELETE, "delete file")
    entries = audit.tail()
    assert [e["allowed"] for e in entries] == [True, False]


async def test_always_allow(tmp_path: Path) -> None:
    manager = PermissionManager(AuditLog(tmp_path / "audit.jsonl"))
    manager.allow_always(ActionCategory.FILE_WRITE)
    await manager.require(ActionCategory.FILE_WRITE, "write file")  # no approver needed

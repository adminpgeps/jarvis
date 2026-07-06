"""Workflow definitions: triggers and ordered actions."""

from __future__ import annotations

import uuid
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class TriggerType(str, Enum):
    MANUAL = "manual"
    SCHEDULE = "schedule"
    EVENT = "event"
    APP_LAUNCH = "app_launch"


class Trigger(BaseModel):
    """What starts a workflow."""

    type: TriggerType = TriggerType.MANUAL
    # For SCHEDULE: seconds interval. For EVENT/APP_LAUNCH: the event/app name.
    interval_seconds: float | None = None
    event: str | None = None


class Action(BaseModel):
    """One step in a workflow: dispatch a goal to an agent."""

    agent: str
    goal: str
    args: dict[str, Any] = Field(default_factory=dict)


class Workflow(BaseModel):
    """A named trigger + ordered list of actions."""

    id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    name: str
    trigger: Trigger = Field(default_factory=Trigger)
    actions: list[Action] = Field(default_factory=list)
    enabled: bool = True

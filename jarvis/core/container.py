"""Minimal dependency-injection container.

Services register factories keyed by type; consumers resolve by type. Instances
are singletons by default.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, TypeVar

T = TypeVar("T")


class Container:
    """Type-keyed service registry with lazy singleton instantiation."""

    def __init__(self) -> None:
        self._factories: dict[type, Callable[[Container], Any]] = {}
        self._instances: dict[type, Any] = {}

    def register(self, service_type: type[T], factory: Callable[[Container], T]) -> None:
        self._factories[service_type] = factory

    def register_instance(self, service_type: type[T], instance: T) -> None:
        self._instances[service_type] = instance

    def resolve(self, service_type: type[T]) -> T:
        if service_type in self._instances:
            return self._instances[service_type]
        if service_type not in self._factories:
            raise KeyError(f"No factory registered for {service_type.__name__}")
        instance = self._factories[service_type](self)
        self._instances[service_type] = instance
        return instance

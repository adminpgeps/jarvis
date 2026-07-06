"""Exception hierarchy for JARVIS."""

from __future__ import annotations


class JarvisError(Exception):
    """Base class for all JARVIS errors."""


class ProviderError(JarvisError):
    """Raised when an AI provider fails."""


class AgentError(JarvisError):
    """Raised when an agent fails to execute a task."""


class PermissionDenied(JarvisError):
    """Raised when the user denies a sensitive action."""


class PluginError(JarvisError):
    """Raised when a plugin fails to load or execute."""


class MemoryError_(JarvisError):
    """Raised when a memory backend fails."""

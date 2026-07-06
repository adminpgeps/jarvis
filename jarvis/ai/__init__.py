"""AI provider abstraction layer.

Any provider implementing :class:`AIProvider` can back the whole application.
Swap models/providers via configuration without touching the rest of the code.
"""

from jarvis.ai.base import AIProvider, ChatMessage, ChatResponse
from jarvis.ai.factory import create_provider

__all__ = ["AIProvider", "ChatMessage", "ChatResponse", "create_provider"]

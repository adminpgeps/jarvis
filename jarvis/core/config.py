"""Application configuration via pydantic-settings.

All settings can be overridden with environment variables prefixed with ``JARVIS_``
or a ``.env`` file in the working directory.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AISettings(BaseSettings):
    """Settings for the AI provider layer."""

    model_config = SettingsConfigDict(env_prefix="JARVIS_AI_", env_file=".env", extra="ignore")

    provider: str = "ollama"
    model: str = "nemotron-3-super:cloud"
    ollama_host: str = "http://localhost:11434"
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    gemini_api_key: str = ""
    temperature: float = 0.7
    max_tokens: int = 4096
    request_timeout_seconds: float = 120.0


class Settings(BaseSettings):
    """Top-level application settings."""

    model_config = SettingsConfigDict(env_prefix="JARVIS_", env_file=".env", extra="ignore")

    app_name: str = "JARVIS AI"
    data_dir: Path = Field(default_factory=lambda: Path.home() / ".jarvis")
    log_level: str = "INFO"
    sandbox_mode: bool = False
    wake_word: str = "jarvis"
    ai: AISettings = Field(default_factory=AISettings)

    @property
    def db_path(self) -> Path:
        return self.data_dir / "jarvis.db"

    @property
    def vector_dir(self) -> Path:
        return self.data_dir / "chroma"

    @property
    def cache_dir(self) -> Path:
        return self.data_dir / "cache"

    @property
    def log_dir(self) -> Path:
        return self.data_dir / "logs"

    @property
    def plugin_dir(self) -> Path:
        return self.data_dir / "plugins"

    def ensure_dirs(self) -> None:
        for path in (self.data_dir, self.cache_dir, self.log_dir, self.plugin_dir):
            path.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    """Return the cached global settings instance."""
    return Settings()

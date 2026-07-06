"""Structured logging setup with file rotation and crash reporting."""

from __future__ import annotations

import logging
import logging.handlers
import sys
import traceback
from pathlib import Path
from types import TracebackType

import structlog


def setup_logging(log_dir: Path, level: str = "INFO") -> None:
    """Configure structlog + stdlib logging with rotating file output."""
    log_dir.mkdir(parents=True, exist_ok=True)
    handler = logging.handlers.RotatingFileHandler(
        log_dir / "jarvis.log", maxBytes=5_000_000, backupCount=5, encoding="utf-8"
    )
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(message)s",
        handlers=[handler, logging.StreamHandler(sys.stderr)],
    )
    structlog.configure(
        processors=[
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_logger(
            getattr(logging, level.upper(), logging.INFO)
        ),
        logger_factory=structlog.stdlib.LoggerFactory(),
    )
    sys.excepthook = _make_crash_hook(log_dir)


def _make_crash_hook(log_dir: Path):
    def hook(exc_type: type[BaseException], exc: BaseException, tb: TracebackType | None) -> None:
        report = log_dir / "crash_report.log"
        with report.open("a", encoding="utf-8") as fh:
            fh.write("".join(traceback.format_exception(exc_type, exc, tb)))
            fh.write("\n" + "=" * 80 + "\n")
        logging.getLogger("jarvis").critical("Unhandled exception", exc_info=(exc_type, exc, tb))

    return hook


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    return structlog.get_logger(name)

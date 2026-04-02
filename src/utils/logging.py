"""Loguru-based structured logging utilities for the Executive Agent."""

import sys
from pathlib import Path

from loguru import logger


def setup_logging(
    level: str = "INFO",
    log_file: Path | None = None,
    rotation: str = "10 MB",
    retention: str = "30 days",
    log_format: str = "{time} | {level} | {module} | {message}",
) -> None:
    """Configure Loguru sinks for console and optional file output.

    Args:
        level: Minimum log level string (e.g. "INFO", "DEBUG").
        log_file: Optional path to a rotating log file.
        rotation: Rotation policy accepted by Loguru (size or time string).
        retention: How long to keep rotated files.
        log_format: Loguru format string for all sinks.

    Returns:
        None
    """
    logger.remove()

    logger.add(
        sys.stderr,
        level=level,
        format=log_format,
        colorize=True,
        backtrace=True,
        diagnose=True,
    )

    if log_file is not None:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        logger.add(
            str(log_file),
            level=level,
            format=log_format,
            rotation=rotation,
            retention=retention,
            compression="zip",
            backtrace=True,
            diagnose=True,
            enqueue=True,
        )


def get_logger(name: str) -> "logger.__class__":  # type: ignore[name-defined]
    """Return a Loguru logger bound with a module name context.

    Args:
        name: Logical module/component name to bind to log records.

    Returns:
        A Loguru logger instance with the ``module`` extra field bound.
    """
    return logger.bind(module=name)

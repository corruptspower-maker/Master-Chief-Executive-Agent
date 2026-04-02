"""Tests for src.utils.logging — Loguru logging setup utilities."""

from pathlib import Path

from src.utils.logging import get_logger, setup_logging


def test_setup_logging_no_file() -> None:
    """setup_logging with no file does not raise."""
    setup_logging(level="DEBUG")


def test_setup_logging_with_file(tmp_path: Path) -> None:
    """setup_logging writes a log file when log_file is given."""
    log_file = tmp_path / "logs" / "agent.log"
    setup_logging(level="INFO", log_file=log_file)
    assert log_file.parent.exists()


def test_get_logger_returns_bound_logger() -> None:
    """get_logger returns a Loguru logger instance."""
    bound = get_logger("test_module")
    assert bound is not None


def test_get_logger_does_not_raise_on_log() -> None:
    """Calling info/debug on the returned logger does not raise."""
    setup_logging(level="DEBUG")
    bound = get_logger("test_module")
    bound.debug("debug message")
    bound.info("info message")


def test_setup_logging_idempotent() -> None:
    """Calling setup_logging multiple times does not raise."""
    setup_logging(level="WARNING")
    setup_logging(level="INFO")

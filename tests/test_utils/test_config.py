"""Tests for src.utils.config — YAML config loader and Pydantic schemas."""

from pathlib import Path

import pytest
import yaml

from src.utils.config import (
    AgentFileConfig,
    AppConfig,
    ConfigLoader,
    EscalationConfig,
    SafetyConfig,
    load_config,
)


@pytest.fixture()
def config_dir() -> Path:
    """Return the real config directory for tests."""
    return Path("config")


def test_load_config_returns_app_config(config_dir: Path) -> None:
    """load_config returns a fully populated AppConfig."""
    cfg = load_config(config_dir)
    assert isinstance(cfg, AppConfig)


def test_agent_config_name(config_dir: Path) -> None:
    """Agent name is loaded from agent.yaml."""
    cfg = load_config(config_dir)
    assert cfg.agent.agent.name == "Executive Agent"


def test_agent_config_self_improvement_disabled(config_dir: Path) -> None:
    """enable_self_improvement is false as specified."""
    cfg = load_config(config_dir)
    assert cfg.agent.agent.enable_self_improvement is False


def test_safety_config_has_forbidden_actions(config_dir: Path) -> None:
    """safety.yaml forbidden_actions is loaded."""
    cfg = load_config(config_dir)
    assert "registry_edit" in cfg.safety.forbidden_actions


def test_escalation_config_fallback_chain(config_dir: Path) -> None:
    """escalation.yaml fallback_chain is loaded."""
    cfg = load_config(config_dir)
    assert len(cfg.escalation.fallback_chain) == 3


def test_tools_config_has_tools(config_dir: Path) -> None:
    """tools.yaml tools dict is populated."""
    cfg = load_config(config_dir)
    assert "file_tool" in cfg.tools.tools


def test_config_loader_class(config_dir: Path) -> None:
    """ConfigLoader.load_all returns same result as load_config."""
    loader = ConfigLoader(config_dir)
    cfg = loader.load_all()
    assert isinstance(cfg, AppConfig)


def test_config_loader_load_file(config_dir: Path) -> None:
    """ConfigLoader.load_file returns a dict for a known file."""
    loader = ConfigLoader(config_dir)
    data = loader.load_file("agent.yaml")
    assert "agent" in data


def test_load_config_missing_dir(tmp_path: Path) -> None:
    """load_config with a dir containing no files returns default AppConfig."""
    empty_dir = tmp_path / "empty_config"
    empty_dir.mkdir()
    cfg = load_config(empty_dir)
    assert isinstance(cfg, AppConfig)


def test_agent_file_config_defaults() -> None:
    """AgentFileConfig has sensible defaults when constructed empty."""
    cfg = AgentFileConfig()
    assert cfg.agent.max_concurrent_tasks == 3


def test_safety_config_model_defaults() -> None:
    """SafetyConfig defaults to empty lists."""
    cfg = SafetyConfig()
    assert cfg.require_confirmation == []
    assert cfg.forbidden_actions == []


def test_escalation_config_model_defaults() -> None:
    """EscalationConfig defaults to empty fallback_chain."""
    cfg = EscalationConfig()
    assert cfg.fallback_chain == []


def test_env_override(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Environment variables substitute ${VAR} placeholders in YAML."""
    monkeypatch.setenv("TEST_ENDPOINT", "http://overridden:9999/v1")
    config_file = tmp_path / "agent.yaml"
    config_file.write_text(
        yaml.dump({"agent": {"name": "${TEST_ENDPOINT}", "version": "0.1.0"}}),
        encoding="utf-8",
    )
    cfg = load_config(tmp_path)
    assert cfg.agent.agent.name == "http://overridden:9999/v1"

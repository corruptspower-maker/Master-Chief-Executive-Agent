"""YAML configuration loader with Pydantic v2 schema validation."""

import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field


class LoggingConfig(BaseModel):
    """Logging sub-configuration."""

    model_config = ConfigDict(extra="allow")

    level: str = "INFO"
    format: str = "{time} | {level} | {module} | {message}"
    rotation: str = "10 MB"
    retention: str = "30 days"


class AgentConfig(BaseModel):
    """Top-level agent behaviour configuration."""

    model_config = ConfigDict(extra="allow")

    name: str = "Executive Agent"
    version: str = "0.1.0"
    max_concurrent_tasks: int = 3
    heartbeat_interval_seconds: int = 30
    task_timeout_seconds: int = 300
    enable_self_improvement: bool = False
    graceful_degradation: bool = True


class AgentFileConfig(BaseModel):
    """Schema for agent.yaml."""

    model_config = ConfigDict(extra="allow")

    agent: AgentConfig = Field(default_factory=AgentConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)


class ModelsConfig(BaseModel):
    """Schema for models.yaml — allows arbitrary nesting."""

    model_config = ConfigDict(extra="allow")


class ToolsConfig(BaseModel):
    """Schema for tools.yaml."""

    model_config = ConfigDict(extra="allow")

    tools: dict[str, Any] = Field(default_factory=dict)


class MemoryConfig(BaseModel):
    """Schema for memory.yaml."""

    model_config = ConfigDict(extra="allow")


class SafetyConfig(BaseModel):
    """Schema for safety.yaml."""

    model_config = ConfigDict(extra="allow")

    require_confirmation: list[str] = Field(default_factory=list)
    forbidden_actions: list[str] = Field(default_factory=list)


class EscalationConfig(BaseModel):
    """Schema for escalation.yaml."""

    model_config = ConfigDict(extra="allow")

    fallback_chain: list[str] = Field(default_factory=list)


class AppConfig(BaseModel):
    """Unified application configuration assembled from all YAML files."""

    model_config = ConfigDict(extra="allow")

    agent: AgentFileConfig = Field(default_factory=AgentFileConfig)
    models: ModelsConfig = Field(default_factory=ModelsConfig)
    tools: ToolsConfig = Field(default_factory=ToolsConfig)
    memory: MemoryConfig = Field(default_factory=MemoryConfig)
    safety: SafetyConfig = Field(default_factory=SafetyConfig)
    escalation: EscalationConfig = Field(default_factory=EscalationConfig)


def _load_yaml(path: Path) -> dict[str, Any]:
    """Load a single YAML file and return its contents as a dict.

    Args:
        path: Absolute path to the YAML file.

    Returns:
        Parsed YAML content as a dictionary.

    Raises:
        FileNotFoundError: If the file does not exist.
        yaml.YAMLError: If the file is not valid YAML.
    """
    with path.open("r", encoding="utf-8") as fh:
        data: dict[str, Any] = yaml.safe_load(fh) or {}
    return data


def _apply_env_overrides(data: dict[str, Any]) -> dict[str, Any]:
    """Recursively substitute ``${VAR}`` placeholders with env values.

    Args:
        data: Arbitrary nested dictionary loaded from YAML.

    Returns:
        Dictionary with environment variable values substituted.
    """
    result: dict[str, Any] = {}
    for key, value in data.items():
        if isinstance(value, dict):
            result[key] = _apply_env_overrides(value)
        elif isinstance(value, str) and value.startswith("${") and value.endswith("}"):
            var_name = value[2:-1]
            result[key] = os.environ.get(var_name, value)
        else:
            result[key] = value
    return result


class ConfigLoader:
    """Loads and validates YAML configuration files from a directory.

    Args:
        config_dir: Path to the directory containing YAML config files.
    """

    def __init__(self, config_dir: Path) -> None:
        """Initialise the loader with a config directory path."""
        self._config_dir = config_dir

    def load_file(self, filename: str) -> dict[str, Any]:
        """Load a single named YAML file from the config directory.

        Args:
            filename: Filename relative to the config directory.

        Returns:
            Parsed and env-substituted YAML data.

        Raises:
            FileNotFoundError: If the file does not exist.
        """
        path = self._config_dir / filename
        raw = _load_yaml(path)
        return _apply_env_overrides(raw)

    def load_all(self) -> "AppConfig":
        """Load all standard config files and return a unified AppConfig.

        Returns:
            Validated AppConfig assembled from all config files.
        """
        return load_config(self._config_dir)


def load_config(config_dir: Path | str = Path("config")) -> AppConfig:
    """Load and validate all YAML config files into a single AppConfig.

    Args:
        config_dir: Directory containing the YAML config files.

    Returns:
        Fully validated AppConfig instance.
    """
    load_dotenv()
    cdir = Path(config_dir)

    file_map = {
        "agent": "agent.yaml",
        "models": "models.yaml",
        "tools": "tools.yaml",
        "memory": "memory.yaml",
        "safety": "safety.yaml",
        "escalation": "escalation.yaml",
    }

    raw: dict[str, Any] = {}
    for key, filename in file_map.items():
        path = cdir / filename
        if path.exists():
            data = _load_yaml(path)
            raw[key] = _apply_env_overrides(data)

    agent_raw = raw.get("agent", {})
    return AppConfig(
        agent=AgentFileConfig.model_validate(agent_raw),
        models=ModelsConfig.model_validate(raw.get("models", {})),
        tools=ToolsConfig.model_validate(raw.get("tools", {})),
        memory=MemoryConfig.model_validate(raw.get("memory", {})),
        safety=SafetyConfig.model_validate(raw.get("safety", {})),
        escalation=EscalationConfig.model_validate(raw.get("escalation", {})),
    )

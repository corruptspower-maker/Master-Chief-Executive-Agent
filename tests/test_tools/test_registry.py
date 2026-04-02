"""Tests for src.tools.registry — ToolRegistry and auto-discovery."""

from pathlib import Path
from typing import ClassVar

import pytest

from src.core.models import RiskLevel, ToolResult
from src.tools.base import BaseTool
from src.tools.registry import ToolNotFoundError, ToolRegistry


class _MockTool(BaseTool):
    """Minimal tool for registry tests."""

    name: ClassVar[str] = "mock_tool"
    description: ClassVar[str] = "Mock tool for testing"
    risk_level: ClassVar[RiskLevel] = RiskLevel.SAFE
    parameters_schema: ClassVar[dict] = {}  # type: ignore[type-arg]

    async def execute(self, **kwargs: object) -> ToolResult:
        """Return a successful result."""
        return ToolResult(tool_name=self.name, success=True)

    async def validate_args(self, **kwargs: object) -> tuple[bool, str]:
        """Always valid."""
        return True, ""


class _AnotherTool(BaseTool):
    """Second mock tool for multi-tool tests."""

    name: ClassVar[str] = "another_tool"
    description: ClassVar[str] = "Another test tool"
    risk_level: ClassVar[RiskLevel] = RiskLevel.MODERATE
    parameters_schema: ClassVar[dict] = {}  # type: ignore[type-arg]

    async def execute(self, **kwargs: object) -> ToolResult:
        """Return a successful result."""
        return ToolResult(tool_name=self.name, success=True)

    async def validate_args(self, **kwargs: object) -> tuple[bool, str]:
        """Always valid."""
        return True, ""


@pytest.fixture()
def registry() -> ToolRegistry:
    """Return a fresh empty ToolRegistry."""
    return ToolRegistry()


@pytest.fixture()
def populated_registry() -> ToolRegistry:
    """Return a registry with two tools pre-registered."""
    reg = ToolRegistry()
    reg.register(_MockTool())
    reg.register(_AnotherTool())
    return reg


# ---------------------------------------------------------------------------
# register / get
# ---------------------------------------------------------------------------


def test_register_and_get(registry: ToolRegistry) -> None:
    """Registering a tool makes it retrievable by name."""
    registry.register(_MockTool())
    tool = registry.get("mock_tool")
    assert tool.name == "mock_tool"


def test_get_unknown_raises(registry: ToolRegistry) -> None:
    """Getting an unregistered tool raises ToolNotFoundError."""
    with pytest.raises(ToolNotFoundError):
        registry.get("nonexistent")


def test_register_overwrites(registry: ToolRegistry) -> None:
    """Registering a tool with the same name replaces the previous entry."""
    registry.register(_MockTool())
    registry.register(_MockTool())
    assert len(registry.list_tools()) == 1


# ---------------------------------------------------------------------------
# list_tools
# ---------------------------------------------------------------------------


def test_list_tools_empty(registry: ToolRegistry) -> None:
    """An empty registry returns an empty list."""
    assert registry.list_tools() == []


def test_list_tools_returns_all(populated_registry: ToolRegistry) -> None:
    """list_tools returns all registered tools."""
    tools = populated_registry.list_tools()
    names = {t.name for t in tools}
    assert names == {"mock_tool", "another_tool"}


# ---------------------------------------------------------------------------
# record_call / get_stats
# ---------------------------------------------------------------------------


def test_get_stats_initial(registry: ToolRegistry) -> None:
    """Fresh stats are all zero for an unregistered tool name."""
    stats = registry.get_stats("mock_tool")
    assert stats == {"calls": 0, "successes": 0, "failures": 0}


def test_record_call_success(registry: ToolRegistry) -> None:
    """A successful call increments calls and successes."""
    registry.record_call("mock_tool", success=True)
    stats = registry.get_stats("mock_tool")
    assert stats["calls"] == 1
    assert stats["successes"] == 1
    assert stats["failures"] == 0


def test_record_call_failure(registry: ToolRegistry) -> None:
    """A failed call increments calls and failures."""
    registry.record_call("mock_tool", success=False)
    stats = registry.get_stats("mock_tool")
    assert stats["calls"] == 1
    assert stats["successes"] == 0
    assert stats["failures"] == 1


def test_record_multiple_calls(registry: ToolRegistry) -> None:
    """Multiple calls accumulate correctly."""
    registry.record_call("t", success=True)
    registry.record_call("t", success=True)
    registry.record_call("t", success=False)
    stats = registry.get_stats("t")
    assert stats["calls"] == 3
    assert stats["successes"] == 2
    assert stats["failures"] == 1


# ---------------------------------------------------------------------------
# discover_tools
# ---------------------------------------------------------------------------


def test_discover_tools_empty_dir(tmp_path: Path, registry: ToolRegistry) -> None:
    """discover_tools on an empty directory does nothing."""
    registry.discover_tools(tmp_path)
    assert registry.list_tools() == []


def test_discover_tools_finds_concrete_tools(tmp_path: Path, registry: ToolRegistry) -> None:
    """discover_tools auto-registers concrete BaseTool subclasses."""
    tool_code = """\
from src.core.models import RiskLevel, ToolResult
from src.tools.base import BaseTool

class DiscoveredTool(BaseTool):
    name = "discovered_tool"
    description = "Auto-discovered tool"
    risk_level = RiskLevel.SAFE
    parameters_schema = {}

    async def execute(self, **kwargs):
        return ToolResult(tool_name=self.name, success=True)

    async def validate_args(self, **kwargs):
        return True, ""
"""
    (tmp_path / "sample_tool.py").write_text(tool_code, encoding="utf-8")
    registry.discover_tools(tmp_path)
    tool = registry.get("discovered_tool")
    assert tool.name == "discovered_tool"


def test_discover_tools_skips_init_and_base(tmp_path: Path, registry: ToolRegistry) -> None:
    """discover_tools skips __init__.py, base.py, and registry.py."""
    (tmp_path / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "base.py").write_text("", encoding="utf-8")
    (tmp_path / "registry.py").write_text("", encoding="utf-8")
    registry.discover_tools(tmp_path)
    assert registry.list_tools() == []

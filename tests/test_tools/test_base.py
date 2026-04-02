"""Tests for src.tools.base — abstract BaseTool contract."""

from typing import ClassVar

import pytest

from src.core.models import RiskLevel, ToolResult
from src.tools.base import BaseTool


class _EchoTool(BaseTool):
    """Concrete test double that echoes its input."""

    name: ClassVar[str] = "echo_tool"
    description: ClassVar[str] = "Echoes the input text"
    risk_level: ClassVar[RiskLevel] = RiskLevel.SAFE
    parameters_schema: ClassVar[dict] = {"text": {"type": "string"}}  # type: ignore[type-arg]

    async def execute(self, **kwargs: object) -> ToolResult:
        """Return the text argument as output."""
        text = str(kwargs.get("text", ""))
        return ToolResult(tool_name=self.name, success=True, output=text)

    async def validate_args(self, **kwargs: object) -> tuple[bool, str]:
        """Check that 'text' is present and a string."""
        if "text" not in kwargs:
            return False, "Missing required argument: text"
        return True, ""


class _InvalidTool(BaseTool):
    """Tool with invalid (empty) args that fail validation."""

    name: ClassVar[str] = "invalid_tool"
    description: ClassVar[str] = "Always fails validation"
    risk_level: ClassVar[RiskLevel] = RiskLevel.DANGEROUS
    parameters_schema: ClassVar[dict] = {}  # type: ignore[type-arg]

    async def execute(self, **kwargs: object) -> ToolResult:
        """Never called — validation always fails."""
        return ToolResult(tool_name=self.name, success=False)

    async def validate_args(self, **kwargs: object) -> tuple[bool, str]:
        """Always return invalid."""
        return False, "always invalid"


@pytest.fixture()
def echo_tool() -> _EchoTool:
    """Return an EchoTool instance."""
    return _EchoTool()


@pytest.fixture()
def invalid_tool() -> _InvalidTool:
    """Return an InvalidTool instance."""
    return _InvalidTool()


# ---------------------------------------------------------------------------
# execute
# ---------------------------------------------------------------------------


async def test_execute_returns_tool_result(echo_tool: _EchoTool) -> None:
    """execute returns a ToolResult with success=True."""
    result = await echo_tool.execute(text="hello")
    assert isinstance(result, ToolResult)
    assert result.success is True
    assert result.output == "hello"


async def test_execute_empty_kwargs(echo_tool: _EchoTool) -> None:
    """execute with no kwargs still returns a ToolResult."""
    result = await echo_tool.execute()
    assert result.tool_name == "echo_tool"


# ---------------------------------------------------------------------------
# validate_args
# ---------------------------------------------------------------------------


async def test_validate_args_valid(echo_tool: _EchoTool) -> None:
    """Valid args return (True, '')."""
    valid, msg = await echo_tool.validate_args(text="hello")
    assert valid is True
    assert msg == ""


async def test_validate_args_missing(echo_tool: _EchoTool) -> None:
    """Missing required arg returns (False, <message>)."""
    valid, msg = await echo_tool.validate_args()
    assert valid is False
    assert "text" in msg


# ---------------------------------------------------------------------------
# to_prompt_description
# ---------------------------------------------------------------------------


def test_to_prompt_description_contains_name(echo_tool: _EchoTool) -> None:
    """Prompt description includes tool name."""
    desc = echo_tool.to_prompt_description()
    assert "echo_tool" in desc


def test_to_prompt_description_contains_risk(echo_tool: _EchoTool) -> None:
    """Prompt description includes risk level."""
    desc = echo_tool.to_prompt_description()
    assert "safe" in desc


# ---------------------------------------------------------------------------
# dry_run
# ---------------------------------------------------------------------------


async def test_dry_run_valid(echo_tool: _EchoTool) -> None:
    """dry_run with valid args returns a DRY RUN description."""
    result = await echo_tool.dry_run(text="test")
    assert "[DRY RUN]" in result
    assert "echo_tool" in result


async def test_dry_run_invalid(invalid_tool: _InvalidTool) -> None:
    """dry_run with invalid args returns a validation failure message."""
    result = await invalid_tool.dry_run()
    assert "[DRY RUN]" in result
    assert "Validation failed" in result


# ---------------------------------------------------------------------------
# Abstract enforcement
# ---------------------------------------------------------------------------


def test_cannot_instantiate_abstract() -> None:
    """BaseTool cannot be instantiated directly."""
    with pytest.raises(TypeError):
        BaseTool()  # type: ignore[abstract]

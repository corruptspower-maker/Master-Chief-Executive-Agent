"""Abstract base class defining the contract for all agent tools."""

from abc import ABC, abstractmethod
from typing import ClassVar

from src.core.models import RiskLevel, ToolResult


class BaseTool(ABC):
    """Abstract base for every tool the Executive Agent can invoke.

    Subclasses must define the class-level attributes ``name``,
    ``description``, ``risk_level``, and ``parameters_schema``, and
    must implement ``execute`` and ``validate_args``.
    """

    name: ClassVar[str]
    description: ClassVar[str]
    risk_level: ClassVar[RiskLevel]
    parameters_schema: ClassVar[dict]  # type: ignore[type-arg]

    @abstractmethod
    async def execute(self, **kwargs: object) -> ToolResult:
        """Execute the tool with the provided arguments.

        Args:
            **kwargs: Tool-specific keyword arguments.

        Returns:
            A :class:`ToolResult` describing success or failure.

        Raises:
            NotImplementedError: Must be overridden by concrete tools.
        """

    @abstractmethod
    async def validate_args(self, **kwargs: object) -> tuple[bool, str]:
        """Check that *kwargs* are valid before calling ``execute``.

        Args:
            **kwargs: Candidate arguments for ``execute``.

        Returns:
            A ``(valid, message)`` tuple.  When *valid* is ``False``,
            *message* contains a human-readable explanation.

        Raises:
            NotImplementedError: Must be overridden by concrete tools.
        """

    def to_prompt_description(self) -> str:
        """Return a compact, LLM-readable description of the tool.

        Returns:
            Multi-line string summarising name, description, risk level,
            and parameter schema for inclusion in a system prompt.
        """
        schema_str = str(self.parameters_schema)
        return (
            f"Tool: {self.name}\n"
            f"Description: {self.description}\n"
            f"Risk: {self.risk_level.value}\n"
            f"Parameters: {schema_str}"
        )

    async def dry_run(self, **kwargs: object) -> str:
        """Validate arguments and describe what would happen without executing.

        Args:
            **kwargs: Candidate arguments for ``execute``.

        Returns:
            Human-readable description of the planned action, or an
            error message if the arguments are invalid.
        """
        valid, message = await self.validate_args(**kwargs)
        if not valid:
            return f"[DRY RUN] Validation failed: {message}"
        return (
            f"[DRY RUN] Would execute '{self.name}' "
            f"with args: {kwargs}"
        )

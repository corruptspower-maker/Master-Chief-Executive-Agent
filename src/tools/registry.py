"""Tool registry with auto-discovery and runtime registration."""

import importlib
import importlib.util
import inspect
from collections import defaultdict
from pathlib import Path
from typing import Any

from src.tools.base import BaseTool


class ToolNotFoundError(Exception):
    """Raised when a requested tool is not present in the registry."""


class ToolRegistry:
    """Central store for all available tools.

    Tools are registered by name and can be retrieved, listed, or
    discovered automatically from a directory of Python modules.
    """

    def __init__(self) -> None:
        """Initialise an empty registry with zeroed statistics."""
        self._tools: dict[str, BaseTool] = {}
        self._stats: dict[str, dict[str, int]] = defaultdict(
            lambda: {"calls": 0, "successes": 0, "failures": 0}
        )

    def register(self, tool: BaseTool) -> None:
        """Add a tool to the registry, overwriting any existing entry.

        Args:
            tool: Concrete :class:`BaseTool` instance to register.
        """
        self._tools[tool.name] = tool

    def get(self, name: str) -> BaseTool:
        """Retrieve a tool by its registered name.

        Args:
            name: The tool's ``name`` attribute.

        Returns:
            The :class:`BaseTool` instance registered under *name*.

        Raises:
            ToolNotFoundError: If no tool with *name* exists.
        """
        if name not in self._tools:
            raise ToolNotFoundError(f"Tool '{name}' is not registered.")
        return self._tools[name]

    def list_tools(self) -> list[BaseTool]:
        """Return all registered tools.

        Returns:
            List of all :class:`BaseTool` instances in insertion order.
        """
        return list(self._tools.values())

    def record_call(self, tool_name: str, *, success: bool) -> None:
        """Update usage statistics after a tool has been called.

        Args:
            tool_name: Name of the tool that was called.
            success: Whether the execution succeeded.
        """
        stats = self._stats[tool_name]
        stats["calls"] += 1
        if success:
            stats["successes"] += 1
        else:
            stats["failures"] += 1

    def get_stats(self, tool_name: str) -> dict[str, Any]:
        """Return usage statistics for a specific tool.

        Args:
            tool_name: Name of the tool to query.

        Returns:
            Dict with keys ``calls``, ``successes``, and ``failures``.
        """
        return dict(self._stats[tool_name])

    def discover_tools(self, tools_dir: Path) -> None:
        """Auto-discover and register tools from Python files in a directory.

        Each ``.py`` file in *tools_dir* (excluding ``__init__.py`` and
        ``base.py``) is imported and all concrete :class:`BaseTool`
        subclasses with a non-empty ``name`` attribute are instantiated
        and registered.

        Args:
            tools_dir: Directory to scan for tool modules.

        Raises:
            ImportError: If a module cannot be imported.
        """
        for py_file in sorted(tools_dir.glob("*.py")):
            if py_file.name in {"__init__.py", "base.py", "registry.py"}:
                continue
            self._import_and_register(py_file)

    def _import_and_register(self, py_file: Path) -> None:
        """Import a single module and register all BaseTool subclasses.

        Args:
            py_file: Path to the Python source file.
        """
        module_name = f"src.tools.{py_file.stem}"
        spec = importlib.util.spec_from_file_location(module_name, py_file)
        if spec is None or spec.loader is None:
            return
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)  # type: ignore[union-attr]

        for _attr_name, obj in inspect.getmembers(module, inspect.isclass):
            if (
                issubclass(obj, BaseTool)
                and obj is not BaseTool
                and not inspect.isabstract(obj)
            ):
                instance: BaseTool = obj()
                if instance.name:
                    self.register(instance)

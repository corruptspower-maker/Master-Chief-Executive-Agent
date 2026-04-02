"""Pytest fixtures shared across the entire test suite."""

import pytest

from src.core.models import (
    AuditEntry,
    EscalationReason,
    EscalationRequest,
    EscalationTier,
    MemoryEntry,
    Plan,
    PlanStep,
    RiskLevel,
    Task,
    TaskStatus,
    ToolResult,
    UserRequest,
)


@pytest.fixture()
def sample_user_request() -> UserRequest:
    """Return a minimal valid UserRequest."""
    return UserRequest(text="Summarise last week's sales figures")


@pytest.fixture()
def sample_plan_step() -> PlanStep:
    """Return a minimal valid PlanStep."""
    return PlanStep(description="Fetch sales data from CRM")


@pytest.fixture()
def sample_plan(sample_plan_step: PlanStep) -> Plan:
    """Return a valid Plan containing one step."""
    return Plan(
        task_id="test-task-id",
        steps=[sample_plan_step],
        reasoning="Single-step retrieval plan",
        confidence=0.9,
    )


@pytest.fixture()
def sample_task(sample_user_request: UserRequest, sample_plan: Plan) -> Task:
    """Return a Task in PLANNING status with a plan attached."""
    task = Task(request=sample_user_request, status=TaskStatus.PLANNING)
    task.plan = sample_plan
    return task


@pytest.fixture()
def sample_tool_result() -> ToolResult:
    """Return a successful ToolResult."""
    return ToolResult(
        tool_name="file_tool",
        success=True,
        output="File read successfully",
        execution_time_ms=42,
    )


@pytest.fixture()
def sample_escalation_request(sample_plan_step: PlanStep) -> EscalationRequest:
    """Return a valid EscalationRequest."""
    return EscalationRequest(
        reason=EscalationReason.REPEATED_FAILURE,
        tier=EscalationTier.TIER1_COPILOT,
        task_description="Generate a data pipeline",
        steps_attempted=[sample_plan_step],
        errors_encountered=["Tool timed out", "File not found"],
    )


@pytest.fixture()
def sample_memory_entry() -> MemoryEntry:
    """Return a valid MemoryEntry."""
    return MemoryEntry(
        category="episodic",
        content="User prefers concise output",
        importance=0.8,
    )


@pytest.fixture()
def sample_audit_entry() -> AuditEntry:
    """Return a valid AuditEntry."""
    return AuditEntry(
        action="file_read",
        risk_level=RiskLevel.SAFE,
        input_summary="Read config.yaml",
        success=True,
    )

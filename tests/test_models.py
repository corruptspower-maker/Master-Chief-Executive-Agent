"""Hypothesis property tests for all Pydantic v2 models in src.core.models."""

from datetime import datetime

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from pydantic import ValidationError

from src.core.models import (
    AuditEntry,
    EscalationReason,
    EscalationRequest,
    EscalationResponse,
    EscalationTier,
    MemoryEntry,
    Plan,
    PlanStep,
    RiskLevel,
    StepStatus,
    Task,
    TaskStatus,
    ToolResult,
    UserRequest,
)

# ---------------------------------------------------------------------------
# Shared strategies
# ---------------------------------------------------------------------------

_text = st.text(min_size=1, max_size=200)
_small_text = st.text(max_size=50)
_confidence = st.floats(min_value=0.0, max_value=1.0, allow_nan=False)
_importance = st.floats(min_value=0.0, max_value=1.0, allow_nan=False)


# ---------------------------------------------------------------------------
# UserRequest
# ---------------------------------------------------------------------------


@given(text=_text, source=_small_text)
@settings(max_examples=50)
def test_user_request_roundtrip(text: str, source: str) -> None:
    """Serialise and deserialise UserRequest; result must equal original."""
    req = UserRequest(text=text, source=source)
    data = req.model_dump()
    restored = UserRequest(**data)
    assert restored.text == req.text
    assert restored.source == req.source
    assert restored.id == req.id


def test_user_request_defaults() -> None:
    """UserRequest must have auto-generated id and default source='cli'."""
    req = UserRequest(text="hello")
    assert req.id
    assert req.source == "cli"
    assert isinstance(req.timestamp, datetime)


def test_user_request_unique_ids() -> None:
    """Each UserRequest must receive a distinct UUID."""
    ids = {UserRequest(text="x").id for _ in range(50)}
    assert len(ids) == 50


# ---------------------------------------------------------------------------
# PlanStep
# ---------------------------------------------------------------------------


@given(description=_text, retry_count=st.integers(min_value=0, max_value=10))
@settings(max_examples=50)
def test_plan_step_roundtrip(description: str, retry_count: int) -> None:
    """Serialise and deserialise PlanStep."""
    step = PlanStep(description=description, retry_count=retry_count)
    data = step.model_dump()
    restored = PlanStep(**data)
    assert restored.description == step.description
    assert restored.retry_count == step.retry_count


def test_plan_step_defaults() -> None:
    """PlanStep should start PENDING with no tool or result."""
    step = PlanStep(description="do something")
    assert step.status == StepStatus.PENDING
    assert step.tool_name is None
    assert step.result is None
    assert step.retry_count == 0
    assert step.max_retries == 3


# ---------------------------------------------------------------------------
# Plan
# ---------------------------------------------------------------------------


@given(confidence=_confidence, reasoning=_text)
@settings(max_examples=30)
def test_plan_roundtrip(confidence: float, reasoning: str) -> None:
    """Serialise and deserialise Plan."""
    step = PlanStep(description="step")
    plan = Plan(task_id="tid", steps=[step], reasoning=reasoning, confidence=confidence)
    data = plan.model_dump()
    restored = Plan(**data)
    assert restored.confidence == plan.confidence
    assert restored.reasoning == plan.reasoning


def test_plan_confidence_bounds() -> None:
    """Plan.confidence must be between 0 and 1 inclusive."""
    with pytest.raises(ValidationError):
        Plan(task_id="x", steps=[], reasoning="r", confidence=1.5)
    with pytest.raises(ValidationError):
        Plan(task_id="x", steps=[], reasoning="r", confidence=-0.1)


# ---------------------------------------------------------------------------
# ToolResult
# ---------------------------------------------------------------------------


@given(tool_name=_text, success=st.booleans(), execution_time_ms=st.integers(min_value=0))
@settings(max_examples=50)
def test_tool_result_roundtrip(tool_name: str, success: bool, execution_time_ms: int) -> None:
    """Serialise and deserialise ToolResult."""
    result = ToolResult(
        tool_name=tool_name, success=success, execution_time_ms=execution_time_ms
    )
    data = result.model_dump()
    restored = ToolResult(**data)
    assert restored.tool_name == result.tool_name
    assert restored.success == result.success


def test_tool_result_optional_fields() -> None:
    """ToolResult output and error default to None."""
    result = ToolResult(tool_name="x", success=True)
    assert result.output is None
    assert result.error is None


# ---------------------------------------------------------------------------
# EscalationRequest
# ---------------------------------------------------------------------------


@given(task_description=_text)
@settings(max_examples=30)
def test_escalation_request_roundtrip(task_description: str) -> None:
    """Serialise and deserialise EscalationRequest."""
    req = EscalationRequest(
        reason=EscalationReason.REPEATED_FAILURE,
        tier=EscalationTier.TIER1_VSCODE,
        task_description=task_description,
        steps_attempted=[],
        errors_encountered=[],
    )
    data = req.model_dump()
    restored = EscalationRequest(**data)
    assert restored.task_description == req.task_description
    assert restored.reason == req.reason


def test_escalation_request_defaults() -> None:
    """EscalationRequest should default to empty lists and no code."""
    req = EscalationRequest(
        reason=EscalationReason.CODE_GENERATION,
        tier=EscalationTier.TIER2_CLAUDE_CODE,
        task_description="build it",
        steps_attempted=[],
        errors_encountered=[],
    )
    assert req.current_code is None
    assert req.context == {}
    assert isinstance(req.timestamp, datetime)


# ---------------------------------------------------------------------------
# EscalationResponse
# ---------------------------------------------------------------------------


@given(solution=_text, confidence=_confidence)
@settings(max_examples=30)
def test_escalation_response_roundtrip(solution: str, confidence: float) -> None:
    """Serialise and deserialise EscalationResponse."""
    resp = EscalationResponse(
        request_id="rid",
        tier_used=EscalationTier.TIER3_BROWSER,
        tool_used="browser",
        solution=solution,
        confidence=confidence,
    )
    data = resp.model_dump()
    restored = EscalationResponse(**data)
    assert restored.solution == resp.solution


def test_escalation_response_confidence_bounds() -> None:
    """EscalationResponse.confidence must be in [0, 1]."""
    with pytest.raises(ValidationError):
        EscalationResponse(
            request_id="x",
            tier_used=EscalationTier.TIER1_VSCODE,
            tool_used="t",
            solution="s",
            confidence=2.0,
        )


# ---------------------------------------------------------------------------
# MemoryEntry
# ---------------------------------------------------------------------------


@given(category=_text, content=_text, importance=_importance)
@settings(max_examples=50)
def test_memory_entry_roundtrip(category: str, content: str, importance: float) -> None:
    """Serialise and deserialise MemoryEntry."""
    entry = MemoryEntry(category=category, content=content, importance=importance)
    data = entry.model_dump()
    restored = MemoryEntry(**data)
    assert restored.category == entry.category
    assert restored.content == entry.content
    assert restored.importance == entry.importance


def test_memory_entry_importance_bounds() -> None:
    """MemoryEntry.importance must be in [0, 1]."""
    with pytest.raises(ValidationError):
        MemoryEntry(category="x", content="y", importance=-0.1)
    with pytest.raises(ValidationError):
        MemoryEntry(category="x", content="y", importance=1.1)


def test_memory_entry_defaults() -> None:
    """MemoryEntry should default importance=0.5, access_count=0."""
    entry = MemoryEntry(category="test", content="data")
    assert entry.importance == 0.5
    assert entry.access_count == 0


# ---------------------------------------------------------------------------
# Task
# ---------------------------------------------------------------------------


@given(text=_text)
@settings(max_examples=30)
def test_task_roundtrip(text: str) -> None:
    """Serialise and deserialise Task."""
    req = UserRequest(text=text)
    task = Task(request=req)
    data = task.model_dump()
    restored = Task(**data)
    assert restored.request.text == task.request.text
    assert restored.status == task.status


def test_task_defaults() -> None:
    """New Task should be PENDING with no plan or results."""
    task = Task(request=UserRequest(text="do something"))
    assert task.status == TaskStatus.PENDING
    assert task.plan is None
    assert task.results == []
    assert task.escalations == []
    assert task.started_at is None
    assert task.completed_at is None


# ---------------------------------------------------------------------------
# AuditEntry
# ---------------------------------------------------------------------------


@given(action=_text, input_summary=_text, success=st.booleans())
@settings(max_examples=50)
def test_audit_entry_roundtrip(action: str, input_summary: str, success: bool) -> None:
    """Serialise and deserialise AuditEntry."""
    entry = AuditEntry(
        action=action,
        risk_level=RiskLevel.SAFE,
        input_summary=input_summary,
        success=success,
    )
    data = entry.model_dump()
    restored = AuditEntry(**data)
    assert restored.action == entry.action
    assert restored.success == entry.success


def test_audit_entry_defaults() -> None:
    """AuditEntry should default user_confirmed and error to None."""
    entry = AuditEntry(
        action="test",
        risk_level=RiskLevel.MODERATE,
        input_summary="summary",
        success=True,
    )
    assert entry.user_confirmed is None
    assert entry.error is None
    assert entry.tool_name is None


# ---------------------------------------------------------------------------
# Enum coverage
# ---------------------------------------------------------------------------


def test_all_task_statuses() -> None:
    """All TaskStatus members must be valid string values."""
    for member in TaskStatus:
        assert isinstance(member.value, str)


def test_all_risk_levels() -> None:
    """All RiskLevel members must be valid string values."""
    for member in RiskLevel:
        assert isinstance(member.value, str)


def test_all_step_statuses() -> None:
    """All StepStatus members must be valid string values."""
    for member in StepStatus:
        assert isinstance(member.value, str)


def test_all_escalation_tiers() -> None:
    """All EscalationTier members must be valid string values."""
    for member in EscalationTier:
        assert isinstance(member.value, str)


def test_all_escalation_reasons() -> None:
    """All EscalationReason members must be valid string values."""
    for member in EscalationReason:
        assert isinstance(member.value, str)


# ---------------------------------------------------------------------------
# Default factories must produce unique IDs
# ---------------------------------------------------------------------------


def test_model_ids_are_unique() -> None:
    """Every model that auto-generates an id must produce distinct values."""
    steps = [PlanStep(description="s") for _ in range(20)]
    assert len({s.id for s in steps}) == 20

    reqs = [UserRequest(text="t") for _ in range(20)]
    assert len({r.id for r in reqs}) == 20

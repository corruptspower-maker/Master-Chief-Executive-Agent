"""Core Pydantic v2 data models for the Executive Agent system."""

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class TaskStatus(StrEnum):
    """Lifecycle states for a top-level task."""

    PENDING = "pending"
    PLANNING = "planning"
    EXECUTING = "executing"
    ESCALATED = "escalated"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class RiskLevel(StrEnum):
    """Risk classification for actions and tools."""

    SAFE = "safe"
    MODERATE = "moderate"
    DANGEROUS = "dangerous"
    FORBIDDEN = "forbidden"


class StepStatus(StrEnum):
    """Execution state of an individual plan step."""

    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    SKIPPED = "skipped"
    ESCALATED = "escalated"


class EscalationTier(StrEnum):
    """Available escalation tiers for complex task handling."""

    TIER1_COPILOT = "tier1_copilot"
    TIER2_CLAUDE_CODE = "tier2_claude_code"
    TIER3_CLINE = "tier3_cline"


class EscalationReason(StrEnum):
    """Reasons why a task may be escalated to a higher tier."""

    REPEATED_FAILURE = "repeated_failure"
    COMPLEXITY_EXCEEDED = "complexity_exceeded"
    CONFIDENCE_LOW = "confidence_low"
    CODE_GENERATION = "code_generation"
    DEBUGGING = "debugging"
    ARCHITECTURE_NEEDED = "architecture_needed"
    REASONING_DEPTH = "reasoning_depth"
    MISSING_MCP_TOOL = "missing_mcp_tool"


class UserRequest(BaseModel):
    """Represents a request submitted by the user.

    Attributes:
        id: Unique identifier for the request.
        text: Raw text of the user's request.
        source: Origin of the request (e.g., 'cli', 'api').
        timestamp: UTC time the request was created.
        context: Arbitrary metadata attached to the request.
    """

    id: str = Field(default_factory=lambda: str(uuid4()))
    text: str
    source: str = "cli"
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    context: dict[str, Any] = Field(default_factory=dict)


class PlanStep(BaseModel):
    """A single executable step within a task plan.

    Attributes:
        id: Unique identifier for the step.
        description: Human-readable description of what the step does.
        tool_name: Optional name of the tool to invoke.
        tool_args: Arguments to pass to the tool.
        depends_on: IDs of steps that must complete before this one.
        status: Current execution status.
        result: Output from the step on success.
        error: Error message if the step failed.
        retry_count: Number of times this step has been retried.
        max_retries: Maximum allowed retries before escalation.
    """

    id: str = Field(default_factory=lambda: str(uuid4()))
    description: str
    tool_name: str | None = None
    tool_args: dict[str, Any] = Field(default_factory=dict)
    depends_on: list[str] = Field(default_factory=list)
    status: StepStatus = StepStatus.PENDING
    result: str | None = None
    error: str | None = None
    retry_count: int = 0
    max_retries: int = 3


class Plan(BaseModel):
    """An ordered sequence of steps that fulfils a task.

    Attributes:
        id: Unique identifier for the plan.
        task_id: ID of the parent task.
        steps: Ordered list of plan steps.
        reasoning: Explanation of why this plan was chosen.
        created_at: UTC time the plan was created.
        confidence: Estimated probability of success (0-1).
    """

    id: str = Field(default_factory=lambda: str(uuid4()))
    task_id: str
    steps: list[PlanStep]
    reasoning: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    confidence: float = Field(ge=0.0, le=1.0)


class ToolResult(BaseModel):
    """Outcome produced by executing a tool.

    Attributes:
        tool_name: Name of the tool that was executed.
        success: Whether execution succeeded.
        output: Textual output on success.
        error: Error message on failure.
        execution_time_ms: Wall-clock time in milliseconds.
        side_effects: Human-readable list of side-effects produced.
    """

    tool_name: str
    success: bool
    output: str | None = None
    error: str | None = None
    execution_time_ms: int = 0
    side_effects: list[str] = Field(default_factory=list)


class EscalationRequest(BaseModel):
    """Request to escalate a task to a higher-capability tier.

    Attributes:
        id: Unique identifier for the escalation.
        reason: Categorised reason for escalation.
        tier: Target escalation tier.
        task_description: Brief description of the task.
        steps_attempted: Steps already tried before escalation.
        errors_encountered: List of error messages observed.
        current_code: Relevant code snippet, if any.
        context: Arbitrary extra context.
        timestamp: UTC time the escalation was requested.
    """

    id: str = Field(default_factory=lambda: str(uuid4()))
    reason: EscalationReason
    tier: EscalationTier
    task_description: str
    steps_attempted: list[PlanStep]
    errors_encountered: list[str]
    current_code: str | None = None
    context: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class EscalationResponse(BaseModel):
    """Response from a higher-tier escalation handler.

    Attributes:
        request_id: ID of the originating escalation request.
        tier_used: Escalation tier that produced this response.
        tool_used: Specific tool or model that handled the request.
        solution: Narrative description of the solution.
        suggested_steps: Optional ordered steps to execute.
        code_changes: Suggested code changes, if applicable.
        confidence: Confidence in the proposed solution (0-1).
    """

    request_id: str
    tier_used: EscalationTier
    tool_used: str
    solution: str
    suggested_steps: list[str] = Field(default_factory=list)
    code_changes: str | None = None
    confidence: float = Field(ge=0.0, le=1.0)


class MemoryEntry(BaseModel):
    """A stored memory item persisted across sessions.

    Attributes:
        id: Unique identifier.
        category: Logical category (e.g., 'episodic', 'procedural').
        content: Text content of the memory.
        metadata: Arbitrary metadata dict.
        timestamp: UTC time the entry was created.
        importance: Importance score used for compaction (0-1).
        access_count: How many times this entry has been retrieved.
    """

    id: str = Field(default_factory=lambda: str(uuid4()))
    category: str
    content: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    importance: float = Field(default=0.5, ge=0.0, le=1.0)
    access_count: int = 0


class Task(BaseModel):
    """Top-level task that tracks an entire request lifecycle.

    Attributes:
        id: Unique identifier.
        request: The originating user request.
        status: Current task status.
        plan: Execution plan, once created.
        results: Tool results accumulated during execution.
        escalations: Escalation requests raised during the task.
        started_at: UTC time execution began.
        completed_at: UTC time execution ended.
        error: Top-level error message, if any.
    """

    id: str = Field(default_factory=lambda: str(uuid4()))
    request: UserRequest
    status: TaskStatus = TaskStatus.PENDING
    plan: Plan | None = None
    results: list[ToolResult] = Field(default_factory=list)
    escalations: list[EscalationRequest] = Field(default_factory=list)
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error: str | None = None


class AuditEntry(BaseModel):
    """Immutable audit log record for every significant action.

    Attributes:
        id: Unique identifier.
        timestamp: UTC time of the action.
        action: Name of the action performed.
        tool_name: Tool involved, if any.
        risk_level: Risk classification of the action.
        user_confirmed: Whether the user explicitly confirmed.
        input_summary: Brief summary of inputs.
        output_summary: Brief summary of outputs.
        success: Whether the action succeeded.
        error: Error message if action failed.
    """

    id: str = Field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    action: str
    tool_name: str | None = None
    risk_level: RiskLevel
    user_confirmed: bool | None = None
    input_summary: str
    output_summary: str | None = None
    success: bool
    error: str | None = None


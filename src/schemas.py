"""Pydantic schemas shared across the entire system."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


# ────────────────────────────── Enums ──────────────────────────────


class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    NEEDS_RETRY = "needs_retry"


class AgentRole(str, Enum):
    PLANNER = "planner"
    RETRIEVER = "retriever"
    EXECUTOR = "executor"
    VALIDATOR = "validator"


class ValidationVerdict(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    PARTIAL = "partial"


# ────────────────────────────── Core Models ───────────────────────


class SubTask(BaseModel):
    """A single unit of work produced by the Planner Agent."""

    id: str = Field(default_factory=lambda: uuid4().hex[:8])
    title: str
    description: str
    depends_on: List[str] = Field(default_factory=list)
    agent: AgentRole = AgentRole.EXECUTOR
    status: TaskStatus = TaskStatus.PENDING
    input_data: Dict[str, Any] = Field(default_factory=dict)
    output_data: Dict[str, Any] = Field(default_factory=dict)
    retry_count: int = 0
    error: Optional[str] = None


class ExecutionPlan(BaseModel):
    """Structured plan produced by the Planner, consumed by the Orchestrator."""

    plan_id: str = Field(default_factory=lambda: uuid4().hex)
    query: str
    objective: str
    sub_tasks: List[SubTask]
    created_at: datetime = Field(default_factory=datetime.utcnow)


# ────────────────────────────── Agent I/O ─────────────────────────


class AgentMessage(BaseModel):
    """Standard message envelope passed between agents."""

    id: str = Field(default_factory=lambda: uuid4().hex)
    sender: AgentRole
    receiver: AgentRole
    content: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class RetrievalResult(BaseModel):
    """Single document / chunk returned by the Retriever Agent."""

    content: str
    source: str = ""
    score: float = 0.0
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ExecutionResult(BaseModel):
    """Result produced by the Executor Agent for a sub-task."""

    sub_task_id: str
    success: bool
    output: Any = None
    error: Optional[str] = None
    duration_ms: float = 0.0


class ValidationResult(BaseModel):
    """Output of the Validator Agent."""

    sub_task_id: str
    verdict: ValidationVerdict
    score: float = Field(ge=0.0, le=1.0)
    issues: List[str] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)
    should_retry: bool = False


# ────────────────────────────── API Layer ─────────────────────────


class QueryRequest(BaseModel):
    """Incoming API request from the user."""

    query: str = Field(..., min_length=1, max_length=5000)
    context: Dict[str, Any] = Field(default_factory=dict)
    session_id: Optional[str] = None


class QueryResponse(BaseModel):
    """Final API response returned to the user."""

    session_id: str
    query: str
    answer: str
    plan: Optional[ExecutionPlan] = None
    execution_results: List[ExecutionResult] = Field(default_factory=list)
    validation_results: List[ValidationResult] = Field(default_factory=list)
    total_duration_ms: float = 0.0
    metadata: Dict[str, Any] = Field(default_factory=dict)


class HealthResponse(BaseModel):
    status: str = "healthy"
    version: str = "1.0.0"
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# ────────────────────────────── Memory ────────────────────────────


class MemoryEntry(BaseModel):
    """A single item stored in the Memory Module."""

    id: str = Field(default_factory=lambda: uuid4().hex)
    session_id: str
    role: str  # user | agent | system
    content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class WorkflowState(BaseModel):
    """Snapshot of the full workflow state passed through the orchestrator graph."""

    session_id: str = Field(default_factory=lambda: uuid4().hex)
    original_query: str = ""
    plan: Optional[ExecutionPlan] = None
    retrieval_results: List[RetrievalResult] = Field(default_factory=list)
    execution_results: List[ExecutionResult] = Field(default_factory=list)
    validation_results: List[ValidationResult] = Field(default_factory=list)
    current_iteration: int = 0
    max_iterations: int = 3
    final_answer: str = ""
    error: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

"""Unit tests for the schemas module."""

import pytest
from src.schemas import (
    SubTask,
    ExecutionPlan,
    AgentRole,
    TaskStatus,
    ValidationResult,
    ValidationVerdict,
    WorkflowState,
    QueryRequest,
)


class TestSubTask:
    def test_defaults(self):
        t = SubTask(title="Test", description="Do something")
        assert t.status == TaskStatus.PENDING
        assert t.agent == AgentRole.EXECUTOR
        assert t.depends_on == []
        assert t.retry_count == 0

    def test_auto_id(self):
        t = SubTask(title="X", description="Y")
        assert len(t.id) == 8


class TestExecutionPlan:
    def test_plan_creation(self):
        plan = ExecutionPlan(
            query="test query",
            objective="test",
            sub_tasks=[
                SubTask(title="T1", description="D1"),
                SubTask(title="T2", description="D2"),
            ],
        )
        assert len(plan.sub_tasks) == 2
        assert plan.query == "test query"


class TestValidationResult:
    def test_score_bounds(self):
        r = ValidationResult(
            sub_task_id="t1",
            verdict=ValidationVerdict.PASS,
            score=0.95,
        )
        assert 0 <= r.score <= 1

    def test_fail_verdict(self):
        r = ValidationResult(
            sub_task_id="t1",
            verdict=ValidationVerdict.FAIL,
            score=0.2,
            issues=["Incorrect data"],
            should_retry=True,
        )
        assert r.should_retry is True
        assert len(r.issues) == 1


class TestQueryRequest:
    def test_min_length(self):
        with pytest.raises(Exception):
            QueryRequest(query="")

    def test_valid_request(self):
        req = QueryRequest(query="What is AI?")
        assert req.session_id is None
        assert req.context == {}

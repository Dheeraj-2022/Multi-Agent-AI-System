"""Unit tests for agents with mocked LLM."""

import pytest
from unittest.mock import AsyncMock

from src.agents.planner import PlannerAgent
from src.agents.executor import ExecutorAgent
from src.agents.validator import ValidatorAgent
from src.schemas import AgentRole, TaskStatus, ValidationVerdict


class TestPlannerAgent:
    @pytest.mark.asyncio
    async def test_creates_plan(self, mock_llm, memory):
        # Override ask_json to return a valid plan structure.
        mock_llm.ask_json = AsyncMock(return_value={
            "objective": "Find the best laptop",
            "sub_tasks": [
                {
                    "id": "t1",
                    "title": "Gather requirements",
                    "description": "Identify user needs",
                    "agent": "retriever",
                    "depends_on": [],
                    "input_data": {},
                },
                {
                    "id": "t2",
                    "title": "Compare options",
                    "description": "Compare laptop specs",
                    "agent": "executor",
                    "depends_on": ["t1"],
                    "input_data": {},
                },
            ],
        })

        planner = PlannerAgent(llm=mock_llm, memory=memory)
        result = await planner.run({"query": "Best laptop under ₹80,000", "session_id": "s1"})

        assert "plan" in result
        plan = result["plan"]
        assert len(plan["sub_tasks"]) == 2
        assert plan["sub_tasks"][0]["agent"] == "retriever"
        assert plan["sub_tasks"][1]["depends_on"] == ["t1"]


class TestExecutorAgent:
    @pytest.mark.asyncio
    async def test_successful_execution(self, mock_llm, memory):
        executor = ExecutorAgent(llm=mock_llm, memory=memory)
        result = await executor.run({
            "sub_task_id": "t1",
            "task_description": "Calculate 2+2",
            "context": "",
            "session_id": "s1",
        })

        er = result["execution_result"]
        assert er["success"] is True
        assert er["sub_task_id"] == "t1"
        assert er["duration_ms"] > 0

    @pytest.mark.asyncio
    async def test_tool_execution(self, mock_llm, memory):
        async def mock_tool(**kwargs):
            return {"answer": 42}

        executor = ExecutorAgent(llm=mock_llm, memory=memory, tools={"calc": mock_tool})
        result = await executor.run({
            "sub_task_id": "t2",
            "task_description": "Use calculator",
            "tool": "calc",
            "tool_args": {},
            "session_id": "s1",
        })

        er = result["execution_result"]
        assert er["success"] is True
        assert er["output"]["answer"] == 42


class TestValidatorAgent:
    @pytest.mark.asyncio
    async def test_pass_verdict(self, mock_llm, memory):
        mock_llm.ask_json = AsyncMock(return_value={
            "verdict": "pass",
            "score": 0.9,
            "issues": [],
            "suggestions": [],
            "should_retry": False,
        })

        validator = ValidatorAgent(llm=mock_llm, memory=memory)
        result = await validator.run({
            "sub_task_id": "t1",
            "task_description": "Some task",
            "execution_output": '{"result": "good"}',
            "session_id": "s1",
        })

        vr = result["validation_result"]
        assert vr["verdict"] == "pass"
        assert vr["should_retry"] is False
        assert vr["score"] == 0.9

    @pytest.mark.asyncio
    async def test_fail_verdict_triggers_retry(self, mock_llm, memory):
        mock_llm.ask_json = AsyncMock(return_value={
            "verdict": "fail",
            "score": 0.3,
            "issues": ["Incomplete output"],
            "suggestions": ["Add more detail"],
            "should_retry": True,
        })

        validator = ValidatorAgent(llm=mock_llm, memory=memory)
        result = await validator.run({
            "sub_task_id": "t1",
            "task_description": "Some task",
            "execution_output": '{"result": "bad"}',
            "session_id": "s1",
        })

        vr = result["validation_result"]
        assert vr["verdict"] == "fail"
        assert vr["should_retry"] is True

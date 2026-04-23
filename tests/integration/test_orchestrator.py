"""Integration test – full orchestrator pipeline with mocked LLM."""

import pytest
from unittest.mock import AsyncMock

from src.llm.client import LLMClient
from src.memory.memory_module import MemoryModule
from src.orchestrator.engine import Orchestrator


@pytest.mark.asyncio
async def test_full_pipeline(mock_llm, memory):
    """End-to-end pipeline: plan → retrieve → execute → validate → synthesise."""

    call_count = {"n": 0}

    # The LLM is called multiple times with different intents.
    # We route responses based on call order.
    async def routed_ask_json(system_prompt: str, user_prompt: str, **kw):
        call_count["n"] += 1
        n = call_count["n"]

        # Call 1: Planner
        if n == 1:
            return {
                "objective": "Answer the test query",
                "sub_tasks": [
                    {
                        "id": "t1",
                        "title": "Research",
                        "description": "Retrieve relevant information",
                        "agent": "retriever",
                        "depends_on": [],
                    },
                    {
                        "id": "t2",
                        "title": "Analyse",
                        "description": "Analyse the retrieved data",
                        "agent": "executor",
                        "depends_on": ["t1"],
                    },
                ],
            }
        # Call 2: Retriever search queries
        if n == 2:
            return {
                "queries": ["test query"],
                "summary": "Relevant test data retrieved.",
                "sources": ["test_source"],
            }
        # Call 3: Validator for retriever task
        if n == 3:
            return {
                "verdict": "pass",
                "score": 0.85,
                "issues": [],
                "suggestions": [],
                "should_retry": False,
            }
        # Call 4: Executor for analysis task
        if n == 4:
            return {
                "result": "Analysis complete: test insights generated.",
                "reasoning": "Based on retrieved data",
                "confidence": 0.9,
            }
        # Call 5: Validator for executor task
        if n == 5:
            return {
                "verdict": "pass",
                "score": 0.9,
                "issues": [],
                "suggestions": [],
                "should_retry": False,
            }
        # Fallback
        return {"result": "fallback"}

    mock_llm.ask_json = AsyncMock(side_effect=routed_ask_json)
    mock_llm.ask = AsyncMock(return_value="Final synthesised answer for the user.")

    orchestrator = Orchestrator(llm=mock_llm, memory=memory)
    response = await orchestrator.execute(
        query="What is the best approach to testing?",
        session_id="test-session-001",
    )

    assert response.session_id == "test-session-001"
    assert response.answer == "Final synthesised answer for the user."
    assert response.plan is not None
    assert len(response.plan.sub_tasks) == 2
    assert response.total_duration_ms > 0

    # Memory should have entries.
    ctx = memory.get_context("test-session-001")
    assert len(ctx) >= 1


@pytest.mark.asyncio
async def test_feedback_loop(mock_llm, memory):
    """Test that the validator can trigger a retry loop."""

    call_count = {"n": 0}

    async def routed_ask_json(system_prompt: str, user_prompt: str, **kw):
        call_count["n"] += 1
        n = call_count["n"]

        if n == 1:  # Planner
            return {
                "objective": "Test retry",
                "sub_tasks": [{
                    "id": "t1",
                    "title": "Do task",
                    "description": "A task that needs retry",
                    "agent": "executor",
                    "depends_on": [],
                }],
            }
        if n == 2:  # Executor – first attempt
            return {"result": "Incomplete", "reasoning": "first try", "confidence": 0.4}
        if n == 3:  # Validator – FAIL → retry
            return {
                "verdict": "fail",
                "score": 0.3,
                "issues": ["Incomplete result"],
                "suggestions": ["Add more detail"],
                "should_retry": True,
            }
        if n == 4:  # Executor – second attempt (with feedback)
            return {"result": "Complete answer", "reasoning": "retry with feedback", "confidence": 0.9}
        if n == 5:  # Validator – PASS
            return {
                "verdict": "pass",
                "score": 0.9,
                "issues": [],
                "suggestions": [],
                "should_retry": False,
            }
        return {"result": "fallback"}

    mock_llm.ask_json = AsyncMock(side_effect=routed_ask_json)
    mock_llm.ask = AsyncMock(return_value="Final answer after retry.")

    orchestrator = Orchestrator(llm=mock_llm, memory=memory)
    response = await orchestrator.execute(query="Retry test", session_id="retry-session")

    assert response.answer == "Final answer after retry."
    # Should have 2 execution results (first attempt + retry).
    assert len(response.execution_results) == 2
    # Should have 2 validation results.
    assert len(response.validation_results) == 2

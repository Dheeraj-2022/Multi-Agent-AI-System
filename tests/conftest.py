"""Shared pytest fixtures and configuration."""

from __future__ import annotations

import asyncio
from typing import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.llm.client import LLMClient
from src.memory.memory_module import MemoryModule


@pytest.fixture(scope="session")
def event_loop():
    """Use a single event loop for all async tests."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def memory() -> MemoryModule:
    """Fresh in-memory MemoryModule."""
    return MemoryModule()


@pytest.fixture
def mock_llm() -> LLMClient:
    """LLMClient with mocked API calls for deterministic testing."""
    client = LLMClient.__new__(LLMClient)
    client.model = "test-model"
    client.temperature = 0.0
    client.max_tokens = 512
    client._client = MagicMock()
    client.logger = MagicMock()

    # Default mock: return a static JSON string.
    async def _mock_complete(messages, **kw):
        return '{"result": "mock output", "reasoning": "test", "confidence": 0.9}'

    async def _mock_complete_json(messages, **kw):
        return {"result": "mock output", "reasoning": "test", "confidence": 0.9}

    async def _mock_ask(system_prompt, user_prompt, **kw):
        return "Mock final answer."

    async def _mock_ask_json(system_prompt, user_prompt, **kw):
        return {"result": "mock output", "reasoning": "test", "confidence": 0.9}

    client.complete = AsyncMock(side_effect=_mock_complete)
    client.complete_json = AsyncMock(side_effect=_mock_complete_json)
    client.ask = AsyncMock(side_effect=_mock_ask)
    client.ask_json = AsyncMock(side_effect=_mock_ask_json)

    return client

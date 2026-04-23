"""Dependency injection helpers for FastAPI routes."""

from __future__ import annotations

from functools import lru_cache

from src.llm.client import LLMClient
from src.memory.memory_module import MemoryModule
from src.orchestrator.engine import Orchestrator


@lru_cache(maxsize=1)
def get_llm() -> LLMClient:
    return LLMClient()


@lru_cache(maxsize=1)
def get_memory() -> MemoryModule:
    return MemoryModule()


@lru_cache(maxsize=1)
def get_orchestrator() -> Orchestrator:
    return Orchestrator(
        llm=get_llm(),
        memory=get_memory(),
    )

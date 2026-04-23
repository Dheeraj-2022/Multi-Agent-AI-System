"""Base class for all agents – enforces a common interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict

from src.llm.client import LLMClient
from src.logging_config import get_logger
from src.memory.memory_module import MemoryModule
from src.schemas import AgentRole


class BaseAgent(ABC):
    """Every agent inherits from this and implements ``run``."""

    role: AgentRole

    def __init__(
        self,
        llm: LLMClient | None = None,
        memory: MemoryModule | None = None,
    ) -> None:
        self.llm = llm or LLMClient()
        self.memory = memory or MemoryModule()
        self.logger = get_logger(self.__class__.__name__)

    @abstractmethod
    async def run(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the agent's core logic. Must be implemented by subclasses."""
        ...

    # ── helpers ──────────────────────────────────────────────────────

    def _record(self, session_id: str, content: str) -> None:
        """Add an entry to short-term memory under this agent's role."""
        self.memory.add(session_id, role=self.role.value, content=content)

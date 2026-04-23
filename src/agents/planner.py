"""Planner Agent – decomposes user queries into structured execution plans."""

from __future__ import annotations

import json
from typing import Any, Dict

from src.agents.base import BaseAgent
from src.agents.prompts import PLANNER_SYSTEM_PROMPT
from src.schemas import AgentRole, ExecutionPlan, SubTask, TaskStatus


class PlannerAgent(BaseAgent):
    """Interprets the user query and produces an ``ExecutionPlan``."""

    role = AgentRole.PLANNER

    async def run(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parameters
        ----------
        input_data:
            - ``query`` (str): the original user query.
            - ``session_id`` (str): current session identifier.
            - ``context`` (str, optional): extra context from memory.

        Returns
        -------
        dict with key ``plan`` containing an ``ExecutionPlan`` dict.
        """
        query: str = input_data["query"]
        session_id: str = input_data.get("session_id", "")
        context: str = input_data.get("context", "")

        user_prompt = f"User query:\n{query}"
        if context:
            user_prompt += f"\n\nAdditional context:\n{context}"

        self.logger.info("planner_start", query=query[:120])

        # Ask the LLM for a structured plan (JSON mode).
        raw = await self.llm.ask_json(
            system_prompt=PLANNER_SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )

        # Parse into domain objects.
        plan = self._parse_plan(query, raw)

        self._record(session_id, f"Created plan with {len(plan.sub_tasks)} sub-tasks.")
        self.logger.info("planner_done", sub_tasks=len(plan.sub_tasks))

        return {"plan": plan.model_dump()}

    # ── Private ──────────────────────────────────────────────────────

    @staticmethod
    def _parse_plan(query: str, raw: Dict[str, Any]) -> ExecutionPlan:
        """Convert raw LLM JSON into a validated ``ExecutionPlan``."""
        sub_tasks = []
        for t in raw.get("sub_tasks", []):
            agent_str = t.get("agent", "executor")
            agent = AgentRole.RETRIEVER if agent_str == "retriever" else AgentRole.EXECUTOR
            sub_tasks.append(
                SubTask(
                    id=t.get("id", ""),
                    title=t.get("title", ""),
                    description=t.get("description", ""),
                    depends_on=t.get("depends_on", []),
                    agent=agent,
                    status=TaskStatus.PENDING,
                    input_data=t.get("input_data", {}),
                )
            )
        return ExecutionPlan(
            query=query,
            objective=raw.get("objective", query),
            sub_tasks=sub_tasks,
        )

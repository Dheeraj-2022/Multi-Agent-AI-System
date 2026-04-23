"""Executor Agent – performs computations, API calls, and data processing."""

from __future__ import annotations

import time
from typing import Any, Dict

from src.agents.base import BaseAgent
from src.agents.prompts import EXECUTOR_SYSTEM_PROMPT
from src.schemas import AgentRole, ExecutionResult


class ExecutorAgent(BaseAgent):
    """Carries out individual sub-tasks and returns structured results.

    The Executor can:
    1. Use the LLM for reasoning / generation tasks.
    2. Invoke registered tools (API calls, scripts, DB queries).
    3. Produce ``ExecutionResult`` objects consumed by the Validator.
    """

    role = AgentRole.EXECUTOR

    def __init__(self, tools: Dict[str, Any] | None = None, **kw: Any):
        super().__init__(**kw)
        self.tools: Dict[str, Any] = tools or {}

    async def run(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parameters
        ----------
        input_data:
            - ``sub_task_id`` (str)
            - ``task_description`` (str)
            - ``context`` (str): retrieval or prior-step context.
            - ``session_id`` (str)
            - ``tool`` (str, optional): name of a registered tool to use.
            - ``tool_args`` (dict, optional): arguments for the tool.

        Returns
        -------
        dict with ``execution_result`` – an ``ExecutionResult`` dict.
        """
        sub_task_id: str = input_data.get("sub_task_id", "")
        description: str = input_data.get("task_description", "")
        context: str = input_data.get("context", "")
        session_id: str = input_data.get("session_id", "")
        tool_name: str | None = input_data.get("tool")
        tool_args: Dict[str, Any] = input_data.get("tool_args", {})

        self.logger.info("executor_start", sub_task_id=sub_task_id, description=description[:100])

        t0 = time.perf_counter()

        try:
            # ── Tool-based execution ────────────────────────────────
            if tool_name and tool_name in self.tools:
                output = await self._run_tool(tool_name, tool_args)
            else:
                # ── LLM-based execution ─────────────────────────────
                output = await self._run_llm(description, context)

            duration_ms = (time.perf_counter() - t0) * 1000
            result = ExecutionResult(
                sub_task_id=sub_task_id,
                success=True,
                output=output,
                duration_ms=duration_ms,
            )
            self._record(session_id, f"Executed sub-task {sub_task_id} successfully.")

        except Exception as exc:
            duration_ms = (time.perf_counter() - t0) * 1000
            self.logger.error("executor_error", error=str(exc))
            result = ExecutionResult(
                sub_task_id=sub_task_id,
                success=False,
                error=str(exc),
                duration_ms=duration_ms,
            )
            self._record(session_id, f"Sub-task {sub_task_id} failed: {exc}")

        self.logger.info("executor_done", sub_task_id=sub_task_id, success=result.success)
        return {"execution_result": result.model_dump()}

    # ── LLM execution ────────────────────────────────────────────────

    async def _run_llm(self, description: str, context: str) -> Dict[str, Any]:
        """Use the LLM to reason about the task."""
        user_prompt = f"Task:\n{description}"
        if context:
            user_prompt += f"\n\nContext / Supporting Data:\n{context}"
        return await self.llm.ask_json(
            system_prompt=EXECUTOR_SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )

    # ── Tool execution ───────────────────────────────────────────────

    async def _run_tool(self, tool_name: str, args: Dict[str, Any]) -> Any:
        """Invoke a registered tool function."""
        tool_fn = self.tools[tool_name]
        self.logger.info("tool_invoke", tool=tool_name)
        return await tool_fn(**args)

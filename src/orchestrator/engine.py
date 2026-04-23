"""Orchestrator – coordinates agents through the full execution pipeline.

Flow:
  User Query
    → Planner Agent  (decompose into sub-tasks)
    → for each sub-task (respecting dependency order):
        → Retriever Agent  (if agent == retriever)
        → Executor Agent   (if agent == executor)
        → Validator Agent   (quality check)
        → Feedback loop     (retry on failure, up to N iterations)
    → Synthesiser          (combine all results into final answer)
    → Return to user
"""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Optional

from src.agents.executor import ExecutorAgent
from src.agents.planner import PlannerAgent
from src.agents.prompts import SYNTHESISER_SYSTEM_PROMPT
from src.agents.retriever import RetrieverAgent
from src.agents.validator import ValidatorAgent
from src.config import settings
from src.llm.client import LLMClient
from src.logging_config import get_logger
from src.memory.memory_module import MemoryModule
from src.schemas import (
    AgentRole,
    ExecutionPlan,
    ExecutionResult,
    QueryResponse,
    RetrievalResult,
    SubTask,
    TaskStatus,
    ValidationResult,
    ValidationVerdict,
    WorkflowState,
)

logger = get_logger(__name__)


class Orchestrator:
    """Central coordinator that drives the multi-agent workflow."""

    def __init__(
        self,
        llm: LLMClient | None = None,
        memory: MemoryModule | None = None,
        vector_store: Any | None = None,
        tools: Dict[str, Any] | None = None,
    ) -> None:
        self.llm = llm or LLMClient()
        self.memory = memory or MemoryModule()

        # Instantiate agents – sharing the same LLM client & memory.
        self.planner = PlannerAgent(llm=self.llm, memory=self.memory)
        self.retriever = RetrieverAgent(
            llm=self.llm,
            memory=self.memory,
            vector_store=vector_store,
            tools=tools or {},
        )
        self.executor = ExecutorAgent(llm=self.llm, memory=self.memory, tools=tools or {})
        self.validator = ValidatorAgent(llm=self.llm, memory=self.memory)

        self.max_retries = settings.max_retries
        self.max_feedback_iterations = settings.feedback_loop_max_iterations

    # ── Public entry-point ───────────────────────────────────────────

    async def execute(self, query: str, session_id: str, context: Dict[str, Any] | None = None) -> QueryResponse:
        """Run the full multi-agent pipeline and return a ``QueryResponse``."""
        t0 = time.perf_counter()

        state = WorkflowState(
            session_id=session_id,
            original_query=query,
            max_iterations=self.max_feedback_iterations,
        )

        # Record user query in memory.
        self.memory.add(session_id, "user", query)
        logger.info("orchestrator_start", session_id=session_id, query=query[:120])

        try:
            # Step 1 – Planning
            state = await self._plan(state)

            # Step 2 – Execute sub-tasks (retrieve + execute + validate)
            state = await self._execute_plan(state)

            # Step 3 – Synthesise final answer
            state = await self._synthesise(state)

        except Exception as exc:
            logger.error("orchestrator_error", error=str(exc))
            state.error = str(exc)
            state.final_answer = f"An error occurred: {exc}"

        total_ms = (time.perf_counter() - t0) * 1000

        # Persist memory for future sessions.
        try:
            await self.memory.persist_session(session_id)
        except Exception:
            logger.warning("memory_persist_failed")

        logger.info("orchestrator_done", session_id=session_id, duration_ms=total_ms)

        return QueryResponse(
            session_id=session_id,
            query=query,
            answer=state.final_answer,
            plan=state.plan,
            execution_results=state.execution_results,
            validation_results=state.validation_results,
            total_duration_ms=total_ms,
            metadata=state.metadata,
        )

    # ── Step 1 : Planning ────────────────────────────────────────────

    async def _plan(self, state: WorkflowState) -> WorkflowState:
        """Invoke the Planner Agent to decompose the query."""
        context_str = self.memory.summarise_context(state.session_id)
        result = await self.planner.run({
            "query": state.original_query,
            "session_id": state.session_id,
            "context": context_str,
        })
        state.plan = ExecutionPlan(**result["plan"])
        return state

    # ── Step 2 : Sub-task execution loop ─────────────────────────────

    async def _execute_plan(self, state: WorkflowState) -> WorkflowState:
        """Walk the task graph respecting dependencies, with feedback loops."""
        if state.plan is None:
            return state

        completed: Dict[str, Any] = {}  # sub_task_id -> output

        # Sort tasks topologically (simple: process by order, respecting deps).
        ordered = self._topological_sort(state.plan.sub_tasks)

        for task in ordered:
            task.status = TaskStatus.IN_PROGRESS

            # Gather outputs from dependencies as context.
            dep_context = self._gather_dependency_context(task, completed)

            for iteration in range(1, self.max_feedback_iterations + 1):
                state.current_iteration = iteration

                # ── Retrieve or Execute ─────────────────────────────
                if task.agent == AgentRole.RETRIEVER:
                    agent_output = await self.retriever.run({
                        "task_description": task.description,
                        "session_id": state.session_id,
                    })
                    retrieval_results = [
                        RetrievalResult(**r) for r in agent_output.get("retrieval_results", [])
                    ]
                    state.retrieval_results.extend(retrieval_results)
                    # Feed retrieval into the context for downstream tasks.
                    output_for_task = {
                        "retrieval_summary": "\n".join(r.content for r in retrieval_results)
                    }
                else:
                    exec_output = await self.executor.run({
                        "sub_task_id": task.id,
                        "task_description": task.description,
                        "context": dep_context,
                        "session_id": state.session_id,
                    })
                    exec_result = ExecutionResult(**exec_output["execution_result"])
                    state.execution_results.append(exec_result)
                    output_for_task = exec_result.output if exec_result.success else {}

                # ── Validate ────────────────────────────────────────
                val_output = await self.validator.run({
                    "sub_task_id": task.id,
                    "task_description": task.description,
                    "execution_output": json.dumps(output_for_task, default=str),
                    "session_id": state.session_id,
                })
                val_result = ValidationResult(**val_output["validation_result"])
                state.validation_results.append(val_result)

                # ── Feedback decision ───────────────────────────────
                if val_result.verdict == ValidationVerdict.PASS or not val_result.should_retry:
                    task.status = TaskStatus.COMPLETED
                    completed[task.id] = output_for_task
                    break

                # Retry: feed suggestions back as extra context.
                logger.info(
                    "feedback_retry",
                    sub_task_id=task.id,
                    iteration=iteration,
                    issues=val_result.issues,
                )
                dep_context += (
                    f"\n\n--- Validator feedback (iteration {iteration}) ---\n"
                    f"Issues: {val_result.issues}\n"
                    f"Suggestions: {val_result.suggestions}\n"
                )
                task.retry_count += 1
            else:
                # Exhausted retries.
                task.status = TaskStatus.FAILED
                completed[task.id] = output_for_task  # best-effort

        return state

    # ── Step 3 : Synthesis ───────────────────────────────────────────

    async def _synthesise(self, state: WorkflowState) -> WorkflowState:
        """Combine all sub-task results into a single coherent answer."""
        parts: list[str] = [f"Original query: {state.original_query}\n"]

        for er in state.execution_results:
            parts.append(f"[Sub-task {er.sub_task_id}] Output: {json.dumps(er.output, default=str)}")

        for rr in state.retrieval_results:
            parts.append(f"[Retrieved] {rr.content[:500]}")

        user_prompt = "\n\n".join(parts)

        state.final_answer = await self.llm.ask(
            system_prompt=SYNTHESISER_SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )

        self.memory.add(state.session_id, "agent", state.final_answer)
        return state

    # ── Helpers ──────────────────────────────────────────────────────

    @staticmethod
    def _topological_sort(tasks: List[SubTask]) -> List[SubTask]:
        """Simple topological sort based on ``depends_on`` fields."""
        task_map = {t.id: t for t in tasks}
        visited: set[str] = set()
        ordered: list[SubTask] = []

        def visit(tid: str) -> None:
            if tid in visited:
                return
            visited.add(tid)
            t = task_map.get(tid)
            if t is None:
                return
            for dep in t.depends_on:
                visit(dep)
            ordered.append(t)

        for t in tasks:
            visit(t.id)
        return ordered

    @staticmethod
    def _gather_dependency_context(task: SubTask, completed: Dict[str, Any]) -> str:
        """Concatenate outputs from completed dependencies into a context string."""
        parts = []
        for dep_id in task.depends_on:
            dep_out = completed.get(dep_id)
            if dep_out is not None:
                parts.append(f"[Dependency {dep_id}]: {json.dumps(dep_out, default=str)}")
        return "\n".join(parts)

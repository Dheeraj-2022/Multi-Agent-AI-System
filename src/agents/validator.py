"""Validator Agent – evaluates execution outputs for quality and correctness."""

from __future__ import annotations

from typing import Any, Dict

from src.agents.base import BaseAgent
from src.agents.prompts import VALIDATOR_SYSTEM_PROMPT
from src.schemas import AgentRole, ValidationResult, ValidationVerdict


class ValidatorAgent(BaseAgent):
    """Checks Executor outputs for correctness, completeness, and consistency.

    If the output fails validation, the Validator can request a retry via the
    ``should_retry`` flag, which the orchestrator's feedback loop will honour.
    """

    role = AgentRole.VALIDATOR

    async def run(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parameters
        ----------
        input_data:
            - ``sub_task_id`` (str)
            - ``task_description`` (str): original task.
            - ``execution_output`` (Any): what the Executor produced.
            - ``session_id`` (str)

        Returns
        -------
        dict with ``validation_result`` – a ``ValidationResult`` dict.
        """
        sub_task_id: str = input_data.get("sub_task_id", "")
        description: str = input_data.get("task_description", "")
        execution_output = input_data.get("execution_output", "")
        session_id: str = input_data.get("session_id", "")

        self.logger.info("validator_start", sub_task_id=sub_task_id)

        user_prompt = (
            f"Task description:\n{description}\n\n"
            f"Execution output:\n{execution_output}"
        )

        raw = await self.llm.ask_json(
            system_prompt=VALIDATOR_SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )

        result = self._parse_result(sub_task_id, raw)

        self._record(
            session_id,
            f"Validated sub-task {sub_task_id}: verdict={result.verdict.value}, "
            f"score={result.score:.2f}",
        )
        self.logger.info(
            "validator_done",
            sub_task_id=sub_task_id,
            verdict=result.verdict.value,
            score=result.score,
        )

        return {"validation_result": result.model_dump()}

    # ── Private ──────────────────────────────────────────────────────

    @staticmethod
    def _parse_result(sub_task_id: str, raw: Dict[str, Any]) -> ValidationResult:
        verdict_str = raw.get("verdict", "pass").lower()
        try:
            verdict = ValidationVerdict(verdict_str)
        except ValueError:
            verdict = ValidationVerdict.PARTIAL

        score = float(raw.get("score", 0.5))
        score = max(0.0, min(1.0, score))

        return ValidationResult(
            sub_task_id=sub_task_id,
            verdict=verdict,
            score=score,
            issues=raw.get("issues", []),
            suggestions=raw.get("suggestions", []),
            should_retry=raw.get("should_retry", False),
        )

"""LLM client wrapper – provides a uniform interface to OpenAI (or compatible) models."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from src.config import settings
from src.logging_config import get_logger

logger = get_logger(__name__)


class LLMClient:
    """Thin async wrapper around the OpenAI Chat Completions API."""

    def __init__(
        self,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> None:
        client_kwargs: Dict[str, Any] = {"api_key": settings.openai_api_key}
        if settings.openai_base_url:
            client_kwargs["base_url"] = settings.openai_base_url
        self._client = AsyncOpenAI(**client_kwargs)
        self.model = model or settings.openai_model
        self.temperature = temperature if temperature is not None else settings.openai_temperature
        self.max_tokens = max_tokens or settings.openai_max_tokens

    # ── Core Completion ─────────────────────────────────────────────

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        reraise=True,
    )
    async def complete(
        self,
        messages: List[Dict[str, str]],
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
        response_format: Optional[Dict[str, str]] = None,
    ) -> str:
        """Send chat messages and return the assistant reply text."""
        kwargs: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature if temperature is not None else self.temperature,
            "max_tokens": max_tokens or self.max_tokens,
        }
        if response_format:
            kwargs["response_format"] = response_format

        logger.debug("llm_request", model=self.model, msg_count=len(messages))
        response = await self._client.chat.completions.create(**kwargs)
        content = response.choices[0].message.content or ""
        logger.debug("llm_response", tokens=response.usage.total_tokens if response.usage else 0)
        return content

    # ── JSON-mode helper ────────────────────────────────────────────

    async def complete_json(
        self,
        messages: List[Dict[str, str]],
        *,
        temperature: float | None = None,
    ) -> Dict[str, Any]:
        """Return a parsed JSON dict from the LLM."""
        # Try JSON mode first; fall back to plain completion if unsupported.
        try:
            raw = await self.complete(
                messages,
                temperature=temperature,
                response_format={"type": "json_object"},
            )
        except Exception:
            logger.warning("json_mode_unsupported", msg="Falling back to plain completion")
            raw = await self.complete(messages, temperature=temperature)
        try:
            # Strip markdown fences that some providers wrap around JSON.
            cleaned = raw.strip()
            if cleaned.startswith("```"):
                cleaned = "\n".join(cleaned.split("\n")[1:])
                if cleaned.endswith("```"):
                    cleaned = cleaned[:-3]
                cleaned = cleaned.strip()
            return json.loads(cleaned)
        except json.JSONDecodeError:
            logger.error("json_parse_failed", raw=raw[:500])
            return {"error": "Failed to parse LLM JSON response", "raw": raw}

    # ── Convenience ─────────────────────────────────────────────────

    async def ask(self, system_prompt: str, user_prompt: str, **kwargs: Any) -> str:
        """Quick helper: system + user → assistant reply."""
        return await self.complete(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            **kwargs,
        )

    async def ask_json(self, system_prompt: str, user_prompt: str, **kwargs: Any) -> Dict[str, Any]:
        """Quick helper: system + user → parsed JSON dict."""
        return await self.complete_json(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            **kwargs,
        )

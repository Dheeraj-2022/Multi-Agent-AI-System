"""Web search tool – wraps an HTTP search API for the Retriever / Executor."""

from __future__ import annotations

from typing import Any, Dict, List

import httpx

from src.logging_config import get_logger

logger = get_logger(__name__)

# In production, integrate with SerpAPI, Tavily, Brave Search, etc.
_SEARCH_ENDPOINT = "https://api.tavily.com/search"


async def web_search_tool(
    queries: List[str],
    *,
    api_key: str = "",
    max_results: int = 5,
) -> List[Dict[str, Any]]:
    """Search the web and return a list of result dicts.

    Each result dict has keys: ``content``, ``source``, ``score``, ``metadata``.

    Falls back to a stub if no API key is configured.
    """
    if not api_key:
        logger.warning("web_search_no_key", msg="No API key; returning stub results.")
        return [
            {
                "content": f"[Stub] Search result for: {q}",
                "source": "web_search_stub",
                "score": 0.3,
                "metadata": {"query": q},
            }
            for q in queries[:max_results]
        ]

    results: List[Dict[str, Any]] = []
    async with httpx.AsyncClient(timeout=15) as client:
        for q in queries[:3]:
            try:
                resp = await client.post(
                    _SEARCH_ENDPOINT,
                    json={
                        "api_key": api_key,
                        "query": q,
                        "max_results": max_results,
                        "search_depth": "basic",
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                for item in data.get("results", []):
                    results.append({
                        "content": item.get("content", ""),
                        "source": item.get("url", "web"),
                        "score": item.get("score", 0.5),
                        "metadata": {"title": item.get("title", ""), "query": q},
                    })
            except Exception as exc:
                logger.error("web_search_error", query=q, error=str(exc))

    return results

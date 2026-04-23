"""Generic API caller tool – lets the Executor invoke arbitrary REST APIs."""

from __future__ import annotations

from typing import Any, Dict

import httpx

from src.logging_config import get_logger

logger = get_logger(__name__)


async def api_caller_tool(
    url: str,
    method: str = "GET",
    headers: Dict[str, str] | None = None,
    params: Dict[str, Any] | None = None,
    body: Dict[str, Any] | None = None,
    timeout: int = 30,
) -> Dict[str, Any]:
    """Call an external REST API and return the JSON response.

    Parameters
    ----------
    url : str
        Full URL to call.
    method : str
        HTTP method (GET, POST, PUT, DELETE).
    headers, params, body : optional
        Request configuration.
    timeout : int
        Seconds before giving up.

    Returns
    -------
    dict with keys ``status_code``, ``data``, and optionally ``error``.
    """
    method = method.upper()
    logger.info("api_call_start", url=url, method=method)

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.request(
                method=method,
                url=url,
                headers=headers or {},
                params=params or {},
                json=body,
            )

        data = None
        try:
            data = response.json()
        except Exception:
            data = response.text[:5000]

        logger.info("api_call_done", status=response.status_code)
        return {
            "status_code": response.status_code,
            "data": data,
        }

    except Exception as exc:
        logger.error("api_call_error", url=url, error=str(exc))
        return {
            "status_code": 0,
            "error": str(exc),
        }

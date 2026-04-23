"""FastAPI route definitions – the HTTP interface to the multi-agent system."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query

from src.api.dependencies import get_memory, get_orchestrator
from src.db.session import get_session
from src.db.models import SessionRecord, TaskRecord
from src.memory.memory_module import MemoryModule
from src.orchestrator.engine import Orchestrator
from src.schemas import (
    HealthResponse,
    QueryRequest,
    QueryResponse,
)

router = APIRouter()


# ────────────────────────────── Health ────────────────────────────


@router.get("/health", response_model=HealthResponse, tags=["system"])
async def health_check() -> HealthResponse:
    """Liveness probe."""
    return HealthResponse()


# ────────────────────────────── Query ─────────────────────────────


@router.post("/query", response_model=QueryResponse, tags=["core"])
async def submit_query(
    request: QueryRequest,
    orchestrator: Orchestrator = Depends(get_orchestrator),
) -> QueryResponse:
    """Submit a natural-language query for autonomous multi-agent execution.

    The system will:
    1. Plan sub-tasks.
    2. Retrieve required knowledge.
    3. Execute each task.
    4. Validate outputs.
    5. Return a synthesised final answer.
    """
    session_id = request.session_id or uuid4().hex

    # Persist session record.
    try:
        async with get_session() as db:
            db.add(SessionRecord(id=session_id, query=request.query))
    except Exception:
        pass  # Non-critical – don't block execution.

    response = await orchestrator.execute(
        query=request.query,
        session_id=session_id,
        context=request.context,
    )

    # Update session record with results.
    try:
        async with get_session() as db:
            from sqlalchemy import update

            await db.execute(
                update(SessionRecord)
                .where(SessionRecord.id == session_id)
                .values(
                    final_answer=response.answer[:10_000],
                    status="completed" if not response.metadata.get("error") else "failed",
                    total_duration_ms=response.total_duration_ms,
                    plan_json=response.plan.model_dump() if response.plan else {},
                    updated_at=datetime.utcnow(),
                )
            )
    except Exception:
        pass

    return response


# ────────────────────────────── Session history ───────────────────


@router.get("/sessions/{session_id}", tags=["sessions"])
async def get_session_info(session_id: str) -> Dict[str, Any]:
    """Retrieve stored information about a past session."""
    from sqlalchemy import select

    async with get_session() as db:
        stmt = select(SessionRecord).where(SessionRecord.id == session_id)
        result = await db.execute(stmt)
        record = result.scalar_one_or_none()

    if record is None:
        raise HTTPException(status_code=404, detail="Session not found")

    return {
        "id": record.id,
        "query": record.query,
        "final_answer": record.final_answer,
        "status": record.status,
        "total_duration_ms": record.total_duration_ms,
        "created_at": str(record.created_at),
    }


# ────────────────────────────── Memory ────────────────────────────


@router.get("/memory/{session_id}", tags=["memory"])
async def get_session_memory(
    session_id: str,
    last_n: int = Query(default=20, ge=1, le=100),
    memory: MemoryModule = Depends(get_memory),
) -> Dict[str, Any]:
    """Return short-term + long-term memory for a session."""
    short_term = [e.model_dump() for e in memory.get_context(session_id, last_n)]

    long_term = []
    try:
        entries = await memory.recall(session_id, limit=last_n)
        long_term = [e.model_dump() for e in entries]
    except Exception:
        pass

    return {
        "session_id": session_id,
        "short_term": short_term,
        "long_term": long_term,
    }

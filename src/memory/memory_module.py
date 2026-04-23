"""Memory Module – short-term + long-term memory for agents."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Any, Dict, List, Optional

from src.db.session import get_session
from src.db.models import MemoryRecord
from src.logging_config import get_logger
from src.schemas import MemoryEntry

logger = get_logger(__name__)


class MemoryModule:
    """Manages short-term (in-process) and long-term (persisted) memory.

    Short-term memory  – dict keyed by ``session_id``, holds the current
    workflow conversation so agents have context within a single run.

    Long-term memory – persisted to the database so past interactions can
    be recalled across sessions (e.g. for personalisation or knowledge
    accumulation).
    """

    def __init__(self, max_short_term: int = 50) -> None:
        self._max_short_term = max_short_term
        # session_id -> list[MemoryEntry]
        self._short_term: Dict[str, List[MemoryEntry]] = defaultdict(list)

    # ── Short-term (in-process) ──────────────────────────────────────

    def add(
        self,
        session_id: str,
        role: str,
        content: str,
        metadata: Dict[str, Any] | None = None,
    ) -> MemoryEntry:
        """Append an entry to the short-term buffer for *session_id*."""
        entry = MemoryEntry(
            session_id=session_id,
            role=role,
            content=content,
            metadata=metadata or {},
        )
        buffer = self._short_term[session_id]
        buffer.append(entry)
        # Evict oldest entries if we exceed the window.
        if len(buffer) > self._max_short_term:
            self._short_term[session_id] = buffer[-self._max_short_term :]
        logger.debug("memory_add_short", session_id=session_id, role=role)
        return entry

    def get_context(self, session_id: str, last_n: int | None = None) -> List[MemoryEntry]:
        """Return the short-term history for a session."""
        entries = self._short_term.get(session_id, [])
        if last_n is not None:
            return entries[-last_n:]
        return list(entries)

    def get_context_as_messages(
        self, session_id: str, last_n: int | None = None
    ) -> List[Dict[str, str]]:
        """Return short-term memory formatted as OpenAI-style message dicts."""
        entries = self.get_context(session_id, last_n)
        return [{"role": e.role, "content": e.content} for e in entries]

    def clear_session(self, session_id: str) -> None:
        """Drop all short-term memory for a session."""
        self._short_term.pop(session_id, None)

    # ── Long-term (persisted) ────────────────────────────────────────

    async def persist(self, entry: MemoryEntry) -> None:
        """Write a memory entry to the database for long-term recall."""
        async with get_session() as db:
            record = MemoryRecord(
                id=entry.id,
                session_id=entry.session_id,
                role=entry.role,
                content=entry.content,
                metadata_json=entry.metadata,
                created_at=entry.timestamp,
            )
            db.add(record)
        logger.debug("memory_persist", id=entry.id)

    async def persist_session(self, session_id: str) -> None:
        """Persist all short-term entries for a given session to the DB."""
        entries = self.get_context(session_id)
        for entry in entries:
            await self.persist(entry)
        logger.info("memory_session_persisted", session_id=session_id, count=len(entries))

    async def recall(
        self,
        session_id: str,
        limit: int = 20,
    ) -> List[MemoryEntry]:
        """Load long-term memory entries from the database."""
        from sqlalchemy import select

        async with get_session() as db:
            stmt = (
                select(MemoryRecord)
                .where(MemoryRecord.session_id == session_id)
                .order_by(MemoryRecord.created_at.desc())
                .limit(limit)
            )
            result = await db.execute(stmt)
            records = result.scalars().all()

        return [
            MemoryEntry(
                id=r.id,
                session_id=r.session_id,
                role=r.role,
                content=r.content,
                metadata=r.metadata_json or {},
                timestamp=r.created_at,
            )
            for r in reversed(records)  # chronological order
        ]

    # ── Summary helper ───────────────────────────────────────────────

    def summarise_context(self, session_id: str, max_chars: int = 4000) -> str:
        """Return a condensed string of the short-term context (for prompts)."""
        entries = self.get_context(session_id)
        lines: list[str] = []
        total = 0
        for e in entries:
            line = f"[{e.role}] {e.content}"
            if total + len(line) > max_chars:
                break
            lines.append(line)
            total += len(line)
        return "\n".join(lines)

"""SQLAlchemy ORM models for persistent storage."""

from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from sqlalchemy import Column, DateTime, Float, Integer, String, Text, JSON
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all ORM models."""
    pass


class SessionRecord(Base):
    """Tracks a user session / conversation."""

    __tablename__ = "sessions"

    id = Column(String(64), primary_key=True, default=lambda: uuid4().hex)
    query = Column(Text, nullable=False)
    final_answer = Column(Text, default="")
    status = Column(String(32), default="pending")
    plan_json = Column(JSON, default=dict)
    metadata_json = Column(JSON, default=dict)
    total_duration_ms = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class TaskRecord(Base):
    """Persists individual sub-tasks for audit / replay."""

    __tablename__ = "tasks"

    id = Column(String(64), primary_key=True, default=lambda: uuid4().hex)
    session_id = Column(String(64), nullable=False, index=True)
    title = Column(String(512))
    description = Column(Text)
    agent = Column(String(32))
    status = Column(String(32), default="pending")
    input_json = Column(JSON, default=dict)
    output_json = Column(JSON, default=dict)
    error = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)
    duration_ms = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class MemoryRecord(Base):
    """Long-term memory entries (used by the Memory Module)."""

    __tablename__ = "memories"

    id = Column(String(64), primary_key=True, default=lambda: uuid4().hex)
    session_id = Column(String(64), nullable=False, index=True)
    role = Column(String(32))  # user | agent | system
    content = Column(Text, nullable=False)
    embedding_id = Column(String(128), nullable=True)
    metadata_json = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)

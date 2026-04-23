"""Application configuration loaded from environment variables."""

from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class VectorDBProvider(str, Enum):
    FAISS = "faiss"
    CHROMA = "chroma"
    PINECONE = "pinecone"


class LogFormat(str, Enum):
    JSON = "json"
    CONSOLE = "console"


class Settings(BaseSettings):
    """Central configuration – values come from .env or environment vars."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── LLM ──────────────────────────────────────
    openai_api_key: str = ""
    openai_base_url: str = ""  
    openai_model: str = "gpt-4o"
    openai_temperature: float = 0.2
    openai_max_tokens: int = 4096

    # ── Vector DB ────────────────────────────────
    vector_db_provider: VectorDBProvider = VectorDBProvider.FAISS
    faiss_index_path: str = "./data/faiss_index"
    chroma_persist_dir: str = "./data/chroma"
    pinecone_api_key: str = ""
    pinecone_env: str = ""
    pinecone_index: str = ""

    # ── Database ─────────────────────────────────
    database_url: str = "sqlite+aiosqlite:///./data/multi_agent.db"

    # ── Redis ────────────────────────────────────
    redis_url: str = "redis://localhost:6379/0"

    # ── API ──────────────────────────────────────
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_workers: int = 4
    api_cors_origins: List[str] = Field(default=["http://localhost:3000"])

    # ── Logging ──────────────────────────────────
    log_level: str = "INFO"
    log_format: LogFormat = LogFormat.JSON

    # ── Agent behaviour ──────────────────────────
    max_retries: int = 3
    max_execution_time: int = 120  # seconds
    feedback_loop_max_iterations: int = 3

    # ── Derived helpers ──────────────────────────
    @property
    def data_dir(self) -> Path:
        return Path("./data")


# Singleton – import ``settings`` everywhere.
settings = Settings()

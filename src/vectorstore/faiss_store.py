"""FAISS-backed vector store implementation."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
from openai import AsyncOpenAI

from src.config import settings
from src.logging_config import get_logger
from src.vectorstore.base import VectorStoreBase

logger = get_logger(__name__)

# Embedding dimension for OpenAI text-embedding-3-small.
_EMBED_DIM = 1536
_EMBED_MODEL = "text-embedding-3-small"


class FAISSVectorStore(VectorStoreBase):
    """Local FAISS index with OpenAI embeddings.

    Documents are stored in-memory alongside the FAISS index and can
    optionally be persisted to disk.
    """

    def __init__(self, persist_dir: str | None = None) -> None:
        self.persist_dir = persist_dir or settings.faiss_index_path
        self._client = AsyncOpenAI(api_key=settings.openai_api_key)
        self._documents: List[Dict[str, Any]] = []
        self._index: Any = None  # faiss.IndexFlatIP
        self._loaded = False

    # ── Lazy init ────────────────────────────────────────────────────

    def _ensure_index(self) -> None:
        import faiss

        if self._index is None:
            self._index = faiss.IndexFlatIP(_EMBED_DIM)
            self._try_load()

    # ── Public API ───────────────────────────────────────────────────

    async def add_documents(self, documents: List[Dict[str, Any]]) -> None:
        self._ensure_index()
        texts = [d["content"] for d in documents]
        embeddings = await self._embed(texts)
        vecs = np.array(embeddings, dtype="float32")
        faiss.normalize_L2(vecs)  # type: ignore[attr-defined]
        self._index.add(vecs)
        self._documents.extend(documents)
        self._persist()
        logger.info("faiss_add", count=len(documents))

    async def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        self._ensure_index()
        if self._index.ntotal == 0:
            return []
        q_vec = np.array(await self._embed([query]), dtype="float32")
        import faiss

        faiss.normalize_L2(q_vec)
        scores, indices = self._index.search(q_vec, min(top_k, self._index.ntotal))
        results: List[Dict[str, Any]] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0:
                continue
            doc = self._documents[idx]
            results.append({
                "content": doc["content"],
                "source": doc.get("source", ""),
                "score": float(score),
                "metadata": doc.get("metadata", {}),
            })
        return results

    async def delete(self, ids: List[str]) -> None:
        # FAISS doesn't support deletion natively; rebuild the index.
        self._documents = [d for d in self._documents if d.get("id") not in ids]
        self._index = None
        self._ensure_index()
        if self._documents:
            texts = [d["content"] for d in self._documents]
            embeddings = await self._embed(texts)
            vecs = np.array(embeddings, dtype="float32")
            import faiss

            faiss.normalize_L2(vecs)
            self._index.add(vecs)
        self._persist()

    # ── Embedding ────────────────────────────────────────────────────

    async def _embed(self, texts: List[str]) -> List[List[float]]:
        """Batch-embed texts using OpenAI."""
        resp = await self._client.embeddings.create(model=_EMBED_MODEL, input=texts)
        return [e.embedding for e in resp.data]

    # ── Persistence ──────────────────────────────────────────────────

    def _persist(self) -> None:
        import faiss

        path = Path(self.persist_dir)
        path.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self._index, str(path / "index.faiss"))
        with open(path / "documents.json", "w") as f:
            json.dump(self._documents, f)

    def _try_load(self) -> None:
        import faiss

        path = Path(self.persist_dir)
        idx_file = path / "index.faiss"
        doc_file = path / "documents.json"
        if idx_file.exists() and doc_file.exists():
            self._index = faiss.read_index(str(idx_file))
            with open(doc_file) as f:
                self._documents = json.load(f)
            self._loaded = True
            logger.info("faiss_loaded", docs=len(self._documents))

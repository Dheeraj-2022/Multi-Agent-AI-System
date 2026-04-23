"""Abstract base for all vector store implementations."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List


class VectorStoreBase(ABC):
    """Interface every vector store backend must implement."""

    @abstractmethod
    async def add_documents(self, documents: List[Dict[str, Any]]) -> None:
        """Ingest documents.  Each dict must have a ``content`` key and
        may include ``metadata``.
        """
        ...

    @abstractmethod
    async def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Return the *top_k* most-similar documents to *query*.

        Each returned dict has keys: ``content``, ``score``, ``source``, ``metadata``.
        """
        ...

    @abstractmethod
    async def delete(self, ids: List[str]) -> None:
        """Remove documents by their IDs."""
        ...

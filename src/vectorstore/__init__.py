"""Vector store sub-package – pluggable similarity-search backends."""

from src.vectorstore.base import VectorStoreBase
from src.vectorstore.faiss_store import FAISSVectorStore

__all__ = ["VectorStoreBase", "FAISSVectorStore"]

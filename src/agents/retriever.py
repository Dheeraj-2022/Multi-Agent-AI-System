"""Retriever Agent – fetches knowledge from vector stores and external APIs."""

from __future__ import annotations

from typing import Any, Dict, List

from src.agents.base import BaseAgent
from src.agents.prompts import RETRIEVER_SYSTEM_PROMPT
from src.schemas import AgentRole, RetrievalResult


class RetrieverAgent(BaseAgent):
    """Gathers contextual knowledge required by execution sub-tasks.

    The agent can:
    1. Query a vector database (FAISS / Chroma / Pinecone) via the
       ``vector_store`` passed at construction.
    2. Optionally call external APIs (web search, etc.) via the
       ``tools`` dict.
    3. Use the LLM to synthesise and rank retrieved documents.
    """

    role = AgentRole.RETRIEVER

    def __init__(self, vector_store: Any | None = None, tools: Dict[str, Any] | None = None, **kw: Any):
        super().__init__(**kw)
        self.vector_store = vector_store  # VectorStoreBase instance
        self.tools = tools or {}

    async def run(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parameters
        ----------
        input_data:
            - ``task_description`` (str): what information is needed.
            - ``session_id`` (str)
            - ``queries`` (list[str], optional): pre-defined search queries.

        Returns
        -------
        dict with ``retrieval_results`` – a list of ``RetrievalResult`` dicts.
        """
        description: str = input_data.get("task_description", "")
        session_id: str = input_data.get("session_id", "")
        extra_queries: List[str] = input_data.get("queries", [])

        self.logger.info("retriever_start", description=description[:120])

        # Step 1 – let the LLM generate optimal search queries.
        llm_resp = await self.llm.ask_json(
            system_prompt=RETRIEVER_SYSTEM_PROMPT,
            user_prompt=f"Task:\n{description}",
        )

        queries = llm_resp.get("queries", []) + extra_queries

        # Step 2 – search the vector store.
        results: List[RetrievalResult] = []
        if self.vector_store is not None:
            for q in queries[:5]:
                docs = await self._search_vector_store(q)
                results.extend(docs)

        # Step 3 – optional tool-based retrieval (web search, APIs).
        for tool_name, tool_fn in self.tools.items():
            try:
                tool_results = await tool_fn(queries)
                for tr in tool_results:
                    results.append(
                        RetrievalResult(
                            content=tr.get("content", ""),
                            source=tr.get("source", tool_name),
                            score=tr.get("score", 0.5),
                            metadata=tr.get("metadata", {}),
                        )
                    )
            except Exception as exc:
                self.logger.warning("tool_failed", tool=tool_name, error=str(exc))

        # Step 4 – If no vector store or tools returned anything, use
        #          the LLM's own summary as a fallback.
        if not results:
            summary = llm_resp.get("summary", "")
            if summary:
                results.append(
                    RetrievalResult(content=summary, source="llm_synthesis", score=0.6)
                )

        # De-duplicate by content hash.
        seen = set()
        unique: List[RetrievalResult] = []
        for r in results:
            h = hash(r.content[:200])
            if h not in seen:
                seen.add(h)
                unique.append(r)
        results = sorted(unique, key=lambda r: r.score, reverse=True)[:10]

        self._record(session_id, f"Retrieved {len(results)} documents.")
        self.logger.info("retriever_done", count=len(results))

        return {"retrieval_results": [r.model_dump() for r in results]}

    # ── Private helpers ──────────────────────────────────────────────

    async def _search_vector_store(self, query: str, top_k: int = 5) -> List[RetrievalResult]:
        """Query the vector store and map results to ``RetrievalResult``."""
        try:
            raw_docs = await self.vector_store.search(query, top_k=top_k)
            return [
                RetrievalResult(
                    content=doc.get("content", ""),
                    source=doc.get("source", "vector_db"),
                    score=doc.get("score", 0.0),
                    metadata=doc.get("metadata", {}),
                )
                for doc in raw_docs
            ]
        except Exception as exc:
            self.logger.error("vector_search_failed", error=str(exc))
            return []

"""Semantic search service — unified search across all collections.

Provides query expansion, multi-collection search, and result ranking.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from ai.core.types import SearchResult, TaskType
from ai.llm.router import llm_router
from ai.observability.metrics import metrics
from ai.rag.embeddings import embedding_service
from ai.rag.qdrant_store import qdrant_store, COLLECTIONS

logger = logging.getLogger(__name__)


class SemanticSearch:
    """Unified semantic search across Qdrant collections.

    Features:
    - Query expansion via LLM
    - Multi-collection search with result merging
    - Score normalization and deduplication
    """

    async def search(
        self,
        query: str,
        collections: Optional[List[str]] = None,
        limit_per_collection: int = 5,
        filters: Optional[Dict[str, Any]] = None,
        expand_query: bool = True,
    ) -> List[SearchResult]:
        """Search across one or more collections.

        Args:
            query: Natural language search query.
            collections: Collections to search. None = all.
            limit_per_collection: Max results per collection.
            filters: Optional metadata filters.
            expand_query: Whether to expand query via LLM.

        Returns:
            Merged, deduplicated, ranked results.
        """
        if collections is None:
            collections = list(COLLECTIONS.keys())

        # Optional query expansion
        queries = [query]
        if expand_query:
            expanded = await self._expand_query(query)
            queries.extend(expanded)

        # Generate embeddings for all query variants
        all_results: List[SearchResult] = []

        for q in queries:
            embedding = await embedding_service.embed_query(q)
            if embedding is None:
                continue

            for collection in collections:
                results = await qdrant_store.search(
                    collection,
                    embedding,
                    limit=limit_per_collection,
                    filters=filters,
                )
                for r in results:
                    all_results.append(
                        SearchResult(
                            id=r["id"],
                            score=r["score"],
                            payload=r["payload"],
                            collection=collection,
                        )
                    )

        metrics.increment("rag.search.total")
        # Deduplicate and rank
        return self._rank_results(all_results, limit_per_collection * 2)

    async def search_questions(
        self,
        query: str,
        difficulty: Optional[str] = None,
        question_type: Optional[str] = None,
        tags: Optional[List[str]] = None,
        limit: int = 10,
    ) -> List[SearchResult]:
        """Search questions with filters."""
        filters = {}
        if difficulty:
            filters["difficulty"] = difficulty
        if question_type:
            filters["type"] = question_type

        return await self.search(
            query,
            collections=["questions"],
            limit_per_collection=limit,
            filters=filters if filters else None,
            expand_query=False,
        )

    async def search_solutions(
        self,
        query: str,
        question_id: Optional[str] = None,
        limit: int = 5,
    ) -> List[SearchResult]:
        """Search reference solutions."""
        filters = {"question_id": question_id} if question_id else None

        return await self.search(
            query,
            collections=["solutions"],
            limit_per_collection=limit,
            filters=filters,
            expand_query=False,
        )

    async def search_knowledge(
        self,
        query: str,
        topic: Optional[str] = None,
        limit: int = 10,
    ) -> List[SearchResult]:
        """Search knowledge base."""
        filters = {"topic": topic} if topic else None

        return await self.search(
            query,
            collections=["knowledge_base"],
            limit_per_collection=limit,
            filters=filters,
        )

    async def _expand_query(self, query: str) -> List[str]:
        """Expand query via LLM for better recall."""
        try:
            result = await llm_router.complete_with_prompt(
                task=TaskType.SEARCH,
                prompt_name="search_query_expansion",
                query=query,
                context="academic assessment platform",
            )
            if "error" not in result:
                expanded = result.get("expanded_queries", [])
                if expanded:
                    metrics.increment("rag.query_expansion")
                return expanded
        except Exception as e:
            logger.debug("Query expansion failed: %s", e)
        return []

    def _rank_results(
        self,
        results: List[SearchResult],
        limit: int,
    ) -> List[SearchResult]:
        """Deduplicate by ID, normalize scores across collections, and rank.

        Normalization accounts for per-collection score distributions
        so results from different collections are comparable.
        """
        if not results:
            return []

        # Group by collection for score normalization
        collection_scores: Dict[str, List[float]] = {}
        for r in results:
            collection_scores.setdefault(r.collection, []).append(r.score)

        # Normalize scores within each collection (min-max)
        def normalize(score: float, scores: List[float]) -> float:
            lo, hi = min(scores), max(scores)
            if hi == lo:
                return 1.0
            return (score - lo) / (hi - lo)

        # Deduplicate with best score wins
        seen: Dict[str, SearchResult] = {}
        for r in results:
            if r.id not in seen or r.score > seen[r.id].score:
                seen[r.id] = r

        # Normalize and rank
        ranked = []
        for r in seen.values():
            coll_scores = collection_scores.get(r.collection, [r.score])
            norm_score = normalize(r.score, coll_scores)
            ranked.append((r, norm_score))

        ranked.sort(key=lambda x: x[1], reverse=True)

        # Convert back to SearchResult with normalized score
        result = []
        for r, norm_score in ranked[:limit]:
            r.score = round(norm_score, 4)
            result.append(r)

        return result


# Singleton
semantic_search = SemanticSearch()

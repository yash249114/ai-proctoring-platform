"""Hybrid search — vector + BM25 keyword with MMR diversity ranking.

Combines semantic vector search with BM25 keyword search using
configurable alpha weighting, then applies MMR for diversity.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from ai.core.types import SearchResult
from ai.rag.keyword_index import keyword_index_manager
from ai.rag.qdrant_store import qdrant_store, COLLECTIONS
from ai.rag.search import semantic_search

logger = logging.getLogger(__name__)


def _minmax(scores: List[float]) -> List[float]:
    """Min-max normalize to [0, 1]."""
    if not scores:
        return []
    lo, hi = min(scores), max(scores)
    if hi == lo:
        return [1.0] * len(scores)
    return [(s - lo) / (hi - lo) for s in scores]


class HybridSearch:
    """Hybrid search combining vector and keyword with MMR.

    Args:
        default_alpha: Vector weight (0=pure keyword, 1=pure vector). Default 0.7.
        mmr_lambda: Relevance vs diversity tradeoff. Default 0.5.
    """

    def __init__(self, default_alpha: float = 0.7, mmr_lambda: float = 0.5):
        self.default_alpha = default_alpha
        self.mmr_lambda = mmr_lambda

    async def search(
        self,
        query: str,
        collections: Optional[List[str]] = None,
        limit_per_collection: int = 5,
        filters: Optional[Dict[str, Any]] = None,
        alpha: Optional[float] = None,
        use_mmr: bool = True,
        expand_query: bool = True,
    ) -> List[SearchResult]:
        """Hybrid search across one or more collections.

        Args:
            query: Search query.
            collections: Collections to search (None = all).
            limit_per_collection: Max results per collection.
            filters: Optional metadata filters.
            alpha: Vector weight override (0=pure keyword, 1=pure vector).
            use_mmr: Apply MMR diversity re-ranking.
            expand_query: Expand query via LLM.

        Returns:
            Ranked, deduplicated results with hybrid scores.
        """
        if collections is None:
            collections = list(COLLECTIONS.keys())

        alpha = alpha if alpha is not None else self.default_alpha
        kw_limit = limit_per_collection * 3

        # ── Vector search (via SemanticSearch for query expansion etc.) ──
        vector_results = await semantic_search.search(
            query=query,
            collections=collections,
            limit_per_collection=limit_per_collection,
            filters=filters,
            expand_query=expand_query,
        )

        # ── Keyword search (BM25) ──
        keyword_results = await self._keyword_search(query, collections, kw_limit)

        # ── Merge with hybrid scoring ──
        merged = self._merge(vector_results, keyword_results, alpha)

        # ── MMR diversity re-ranking ──
        if use_mmr and len(merged) > 1:
            merged = self._mmr_rerank(merged)

        return merged[: limit_per_collection * 2]

    async def _keyword_search(
        self,
        query: str,
        collections: List[str],
        limit: int,
    ) -> List[SearchResult]:
        """Run BM25 keyword search across collections."""
        all_results: List[SearchResult] = []

        for collection in collections:
            idx = keyword_index_manager.get_index(collection)
            if idx is None:
                idx = await keyword_index_manager.ensure_index(collection)
            if not idx or not idx.is_ready:
                continue

            for hit in idx.search(query, top_k=limit):
                all_results.append(
                    SearchResult(
                        id=hit["id"],
                        score=hit["score"],
                        payload={},
                        collection=collection,
                    )
                )

        if not all_results:
            return []

        normed = _minmax([r.score for r in all_results])
        for i, r in enumerate(all_results):
            r.score = normed[i]
        return all_results

    def _merge(
        self,
        vector_results: List[SearchResult],
        keyword_results: List[SearchResult],
        alpha: float,
    ) -> List[SearchResult]:
        """Merge vector + keyword results with weighted hybrid scoring."""
        kw: Dict[str, float] = {}
        for r in keyword_results:
            kw[f"{r.collection}:{r.id}"] = r.score

        vec_map: Dict[str, SearchResult] = {}
        for r in vector_results:
            vec_map[f"{r.collection}:{r.id}"] = r

        merged: Dict[str, SearchResult] = {}

        for r in vector_results:
            key = f"{r.collection}:{r.id}"
            kw_score = kw.get(key, 0.0)
            hybrid = alpha * r.score + (1 - alpha) * kw_score
            r.score = round(hybrid, 4)
            r.payload["_hybrid"] = {
                "vector": round(r.score if not kw_score else r.score, 4),
                "keyword": round(kw_score, 4),
                "alpha": alpha,
            }
            merged[key] = r

        for r in keyword_results:
            key = f"{r.collection}:{r.id}"
            if key not in merged:
                hybrid = (1 - alpha) * r.score
                r.payload["_hybrid"] = {
                    "vector": 0.0,
                    "keyword": round(r.score, 4),
                    "alpha": alpha,
                }
                r.score = round(hybrid, 4)
                merged[key] = r

        return sorted(merged.values(), key=lambda x: x.score, reverse=True)

    def _mmr_rerank(self, results: List[SearchResult]) -> List[SearchResult]:
        """Maximum Marginal Relevance for diversity.

        MMR = argmax [ λ * rel(d) - (1-λ) * max sim(d, d_j) ]
        """
        if not results:
            return results

        selected: List[SearchResult] = [results.pop(0)]

        while results and len(selected) < len(results) + len(selected):
            best_idx, best_score = -1, -float("inf")
            for i, cand in enumerate(results):
                relevance = cand.score
                max_sim = max(
                    (self._similarity(cand, sel) for sel in selected),
                    default=0.0,
                )
                mmr = self.mmr_lambda * relevance - (1 - self.mmr_lambda) * max_sim
                if mmr > best_score:
                    best_score = mmr
                    best_idx = i

            if best_idx == -1:
                break
            selected.append(results.pop(best_idx))

        return selected

    def _similarity(self, a: SearchResult, b: SearchResult) -> float:
        """Estimate similarity between two results via tag/topic overlap."""
        sim = 0.0

        tags_a = set(a.payload.get("tags", []) or [])
        tags_b = set(b.payload.get("tags", []) or [])
        if tags_a and tags_b:
            inter = tags_a & tags_b
            union = tags_a | tags_b
            sim += 0.5 * len(inter) / len(union) if union else 0.0

        topic_a = a.payload.get("topic", "")
        topic_b = b.payload.get("topic", "")
        if topic_a and topic_b and topic_a == topic_b:
            sim += 0.3

        if a.collection == b.collection:
            sim += 0.1

        return min(sim, 1.0)


hybrid_search = HybridSearch()

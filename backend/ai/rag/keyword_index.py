"""BM25 keyword index for hybrid search.

Provides Okapi BM25 scoring as a lightweight complement to vector embeddings.
Built lazily by scrolling through Qdrant collection payloads.
"""

from __future__ import annotations

import logging
import math
import re
from collections import Counter
from typing import Any, Dict, List, Optional, Set

logger = logging.getLogger(__name__)

K1 = 1.2
B = 0.75


class BM25Index:
    """In-memory BM25 index for keyword search.

    Maps terms to documents and computes BM25 scores.
    Built from raw text documents.
    """

    def __init__(self, k1: float = K1, b: float = B):
        self.k1 = k1
        self.b = b
        self._documents: Dict[str, str] = {}
        self._term_freqs: Dict[str, Dict[str, int]] = {}
        self._doc_freqs: Dict[str, int] = {}
        self._doc_lengths: Dict[str, int] = {}
        self._avg_doc_length: float = 0.0
        self._num_docs: int = 0
        self._ready = False

    def build(self, documents: Dict[str, str]):
        """Build index from doc_id -> text mapping."""
        self._documents = {}
        self._term_freqs = {}
        self._doc_freqs = {}
        self._doc_lengths = {}

        for doc_id, text in documents.items():
            tokens = self._tokenize(text)
            self._documents[doc_id] = text
            self._doc_lengths[doc_id] = len(tokens)

            term_counts: Dict[str, int] = {}
            for token in tokens:
                term_counts[token] = term_counts.get(token, 0) + 1
            self._term_freqs[doc_id] = term_counts

            for term in term_counts:
                self._doc_freqs[term] = self._doc_freqs.get(term, 0) + 1

        self._num_docs = len(self._documents)
        if self._num_docs > 0:
            self._avg_doc_length = sum(self._doc_lengths.values()) / self._num_docs
        self._ready = self._num_docs > 0

    def search(self, query: str, top_k: int = 10) -> List[Dict[str, Any]]:
        """Search the index, returning ranked doc_id/score pairs."""
        if not self._ready:
            return []

        query_terms = self._tokenize(query)
        if not query_terms:
            return []

        scores: Dict[str, float] = {}
        matched: Set[str] = set()

        for term in query_terms:
            if term not in self._doc_freqs:
                continue
            matched.add(term)
            idf = math.log(
                (self._num_docs - self._doc_freqs[term] + 0.5)
                / (self._doc_freqs[term] + 0.5)
                + 1.0
            )

            for doc_id in self._documents:
                tf = self._term_freqs.get(doc_id, {}).get(term, 0)
                if tf > 0:
                    doc_len = self._doc_lengths.get(doc_id, 0)
                    denom = tf + self.k1 * (
                        1 - self.b + self.b * doc_len / self._avg_doc_length
                    )
                    bm25 = idf * ((tf * (self.k1 + 1)) / denom) if denom > 0 else 0.0
                    scores[doc_id] = scores.get(doc_id, 0.0) + bm25

        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        return [
            {"id": doc_id, "score": round(score, 4), "matched_terms": len(matched)}
            for doc_id, score in ranked[:top_k]
        ]

    def _tokenize(self, text: str) -> List[str]:
        """Tokenize text into lowercase alphanumeric tokens."""
        return re.findall(r"\b[a-z0-9]+\b", text.lower())

    @property
    def is_ready(self) -> bool:
        return self._ready

    @property
    def num_docs(self) -> int:
        return self._num_docs

    def clear(self):
        self._documents.clear()
        self._term_freqs.clear()
        self._doc_freqs.clear()
        self._doc_lengths.clear()
        self._avg_doc_length = 0.0
        self._num_docs = 0
        self._ready = False


COLLECTION_TEXT_FIELDS: Dict[str, List[str]] = {
    "questions": ["title", "description", "question_text", "tags"],
    "solutions": ["content", "explanation", "code"],
    "knowledge_base": ["title", "content", "summary"],
    "rubrics": ["name", "criteria", "description"],
    "performance_history": ["feedback", "weak_areas"],
    "student_profiles": ["skills", "weaknesses", "learning_goals"],
    "violation_context": ["description", "pattern"],
    "interview_sessions": ["question", "answer", "feedback"],
}


class KeywordIndexManager:
    """Manages BM25 indexes per Qdrant collection, built lazily."""

    def __init__(self):
        self._indexes: Dict[str, BM25Index] = {}

    def get_index(self, collection: str) -> Optional[BM25Index]:
        return self._indexes.get(collection)

    async def ensure_index(self, collection: str) -> BM25Index:
        """Build BM25 index for a collection by scrolling Qdrant payloads."""
        from ai.rag.qdrant_store import qdrant_store

        existing = self._indexes.get(collection)
        if existing and existing.is_ready:
            return existing

        idx = BM25Index()
        text_fields = COLLECTION_TEXT_FIELDS.get(collection, ["content"])

        try:
            offset = None
            documents: Dict[str, str] = {}

            while True:
                result = await qdrant_store.scroll(collection, limit=100, offset=offset)
                for point in result.get("points", []):
                    payload = point.get("payload", {})
                    parts = []
                    for field in text_fields:
                        val = payload.get(field)
                        if val:
                            if isinstance(val, list):
                                parts.extend(str(v) for v in val)
                            else:
                                parts.append(str(val))
                    if parts:
                        documents[point["id"]] = " ".join(parts)

                next_offset = result.get("next_offset")
                if not next_offset:
                    break
                offset = next_offset

            if documents:
                idx.build(documents)
                logger.info(
                    "Built BM25 index for '%s' with %d docs",
                    collection, len(documents),
                )
        except Exception as e:
            logger.warning("Failed to build BM25 index for '%s': %s", collection, e)

        self._indexes[collection] = idx
        return idx

    async def refresh(self, collection: Optional[str] = None):
        """Rebuild one or all indexes."""
        if collection:
            self._indexes.pop(collection, None)
            await self.ensure_index(collection)
        else:
            for coll in list(self._indexes.keys()):
                self._indexes.pop(coll, None)
                await self.ensure_index(coll)

    def clear(self):
        self._indexes.clear()


keyword_index_manager = KeywordIndexManager()

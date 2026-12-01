"""Qdrant vector database client with collection management.

Provides typed access to all Qdrant collections used by the platform.
No business logic — pure data access layer.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from ai.core.config import ai_config
from ai.core.utils import generate_record_id

logger = logging.getLogger(__name__)

try:
    from qdrant_client import QdrantClient
    from qdrant_client.models import (
        Distance,
        FieldCondition,
        Filter,
        MatchValue,
        PointStruct,
        ScrollRequest,
        VectorParams,
    )
    QDRANT_AVAILABLE = True
except ImportError:
    QDRANT_AVAILABLE = False

    class Distance:  # noqa: D101 - placeholder so schemas load without qdrant
        COSINE = "Cosine"

    logger.warning("qdrant-client not installed — vector store disabled")


# ── Collection Schemas ──────────────────────────────────────────────

COLLECTIONS = {
    "questions": {
        "description": "Indexed assessment questions",
        "vector_size": ai_config.embedding_dimension,
        "distance": Distance.COSINE,
    },
    "solutions": {
        "description": "Reference solutions and rubrics",
        "vector_size": ai_config.embedding_dimension,
        "distance": Distance.COSINE,
    },
    "knowledge_base": {
        "description": "Learning materials and documentation",
        "vector_size": ai_config.embedding_dimension,
        "distance": Distance.COSINE,
    },
    "student_profiles": {
        "description": "Student skill profiles and history",
        "vector_size": ai_config.embedding_dimension,
        "distance": Distance.COSINE,
    },
    "performance_history": {
        "description": "Student performance records per assessment",
        "vector_size": ai_config.embedding_dimension,
        "distance": Distance.COSINE,
    },
    "violation_context": {
        "description": "Proctoring violation patterns and context",
        "vector_size": ai_config.embedding_dimension,
        "distance": Distance.COSINE,
    },
    "rubrics": {
        "description": "Grading rubrics and scoring criteria",
        "vector_size": ai_config.embedding_dimension,
        "distance": Distance.COSINE,
    },
    "interview_sessions": {
        "description": "Interview session transcripts and feedback",
        "vector_size": ai_config.embedding_dimension,
        "distance": Distance.COSINE,
    },

    # Legacy KB collections (used by KnowledgeBase)
    "learning_resources": {
        "description": "Legacy learning resources",
        "vector_size": ai_config.embedding_dimension,
        "distance": Distance.COSINE,
    },
    "code_patterns": {
        "description": "Legacy code patterns",
        "vector_size": ai_config.embedding_dimension,
        "distance": Distance.COSINE,
    },
    "common_mistakes": {
        "description": "Legacy common mistakes",
        "vector_size": ai_config.embedding_dimension,
        "distance": Distance.COSINE,
    },
    "best_practices": {
        "description": "Legacy best practices",
        "vector_size": ai_config.embedding_dimension,
        "distance": Distance.COSINE,
    },

    # Legacy student profile collections
    "learning_paths": {
        "description": "Legacy learning paths",
        "vector_size": ai_config.embedding_dimension,
        "distance": Distance.COSINE,
    },
}


class QdrantStore:
    """Qdrant vector store client.

    Provides CRUD operations for all collections.
    Handles connection, collection initialization, and query execution.
    """

    def __init__(self):
        self._client: Optional[QdrantClient] = None
        self._initialize()

    def _initialize(self):
        """Connect to Qdrant and ensure collections exist."""
        if not QDRANT_AVAILABLE:
            logger.warning("Qdrant client unavailable")
            return

        try:
            self._client = QdrantClient(
                url=ai_config.qdrant_url,
                api_key=ai_config.qdrant_api_key or None,
            )
            self._ensure_collections()
            logger.info("Connected to Qdrant at %s", ai_config.qdrant_url)
        except Exception as e:
            logger.error("Failed to connect to Qdrant: %s", e)
            self._client = None

    def _ensure_collections(self):
        """Create collections that don't exist."""
        if self._client is None:
            return

        existing = {c.name for c in self._client.get_collections().collections}

        for name, schema in COLLECTIONS.items():
            if name in existing:
                continue
            try:
                self._client.create_collection(
                    collection_name=name,
                    vectors_config=VectorParams(
                        size=schema["vector_size"],
                        distance=schema["distance"],
                    ),
                )
                logger.info("Created collection: %s", name)
            except Exception as e:
                logger.error("Failed to create collection %s: %s", name, e)

    @property
    def is_available(self) -> bool:
        return self._client is not None

    # ── Upsert ─────────────────────────────────────────────────────

    async def upsert(
        self,
        collection: str,
        id: str,
        vector: List[float],
        payload: Dict[str, Any],
    ) -> bool:
        """Insert or update a single point."""
        if not self.is_available:
            return False

        try:
            self._client.upsert(
                collection_name=collection,
                points=[
                    PointStruct(id=id, vector=vector, payload=payload)
                ],
            )
            return True
        except Exception as e:
            logger.error("Upsert failed for %s/%s: %s", collection, id, e)
            return False

    async def upsert_batch(
        self,
        collection: str,
        points: List[Dict[str, Any]],
    ) -> bool:
        """Insert or update multiple points.

        Args:
            collection: Collection name.
            points: List of {"id": str, "vector": list, "payload": dict}.
        """
        if not self.is_available:
            return False

        try:
            structs = [
                PointStruct(id=p["id"], vector=p["vector"], payload=p["payload"])
                for p in points
            ]
            self._client.upsert(collection_name=collection, points=structs)
            return True
        except Exception as e:
            logger.error("Batch upsert failed for %s: %s", collection, e)
            return False

    # ── Search ─────────────────────────────────────────────────────

    async def search(
        self,
        collection: str,
        query_vector: List[float],
        limit: int = 5,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """Semantic search with optional metadata filters.

        Returns:
            List of {"id": str, "score": float, "payload": dict}.
        """
        if not self.is_available:
            return []

        try:
            query_filter = self._build_filter(filters) if filters else None

            results = self._client.search(
                collection_name=collection,
                query_vector=query_vector,
                query_filter=query_filter,
                limit=limit,
            )

            return [
                {
                    "id": r.id,
                    "score": r.score,
                    "payload": r.payload or {},
                }
                for r in results
            ]
        except Exception as e:
            logger.error("Search failed for %s: %s", collection, e)
            return []

    # ── Retrieve ───────────────────────────────────────────────────

    async def retrieve(
        self,
        collection: str,
        ids: List[str],
    ) -> List[Dict[str, Any]]:
        """Retrieve points by ID."""
        if not self.is_available:
            return []

        try:
            results = self._client.retrieve(
                collection_name=collection,
                ids=ids,
            )
            return [
                {"id": r.id, "payload": r.payload or {}}
                for r in results
            ]
        except Exception as e:
            logger.error("Retrieve failed for %s: %s", collection, e)
            return []

    # ── Scroll ─────────────────────────────────────────────────────

    async def scroll(
        self,
        collection: str,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 100,
        offset: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Scroll through collection with optional filters.

        Returns:
            {"points": [...], "next_offset": str | None}
        """
        if not self.is_available:
            return {"points": [], "next_offset": None}

        try:
            query_filter = self._build_filter(filters) if filters else None

            result = self._client.scroll(
                collection_name=collection,
                scroll_filter=query_filter,
                limit=limit,
                offset=offset,
            )

            points = [
                {"id": r.id, "payload": r.payload or {}}
                for r in result[0]
            ]
            next_offset = result[1]

            return {"points": points, "next_offset": next_offset}
        except Exception as e:
            logger.error("Scroll failed for %s: %s", collection, e)
            return {"points": [], "next_offset": None}

    # ── Delete ─────────────────────────────────────────────────────

    async def delete(
        self,
        collection: str,
        ids: List[str],
    ) -> bool:
        """Delete points by ID."""
        if not self.is_available:
            return False

        try:
            self._client.delete(
                collection_name=collection,
                points_selector=ids,
            )
            return True
        except Exception as e:
            logger.error("Delete failed for %s: %s", collection, e)
            return False

    async def delete_by_filter(
        self,
        collection: str,
        filters: Dict[str, Any],
    ) -> bool:
        """Delete points matching filters."""
        if not self.is_available:
            return False

        try:
            query_filter = self._build_filter(filters)
            self._client.delete(
                collection_name=collection,
                points_selector=query_filter,
            )
            return True
        except Exception as e:
            logger.error("Delete by filter failed for %s: %s", collection, e)
            return False

    # ── Stats ──────────────────────────────────────────────────────

    async def get_collection_info(self, collection: str) -> Optional[Dict[str, Any]]:
        """Get collection metadata."""
        if not self.is_available:
            return None

        try:
            info = self._client.get_collection(collection)
            return {
                "name": collection,
                "points_count": info.points_count or 0,
                "vectors_count": info.vectors_count or 0,
                "status": str(info.status),
            }
        except Exception as e:
            logger.error("Get collection info failed for %s: %s", collection, e)
            return None

    async def get_all_stats(self) -> Dict[str, Any]:
        """Get stats for all collections."""
        stats = {}
        for name in COLLECTIONS:
            info = await self.get_collection_info(name)
            if info:
                stats[name] = info
        return stats

    async def set_payload(
        self,
        collection: str,
        id: str,
        payload: Dict[str, Any],
    ) -> bool:
        """Update payload for a point without changing its vector."""
        if not self.is_available:
            return False
        try:
            self._client.set_payload(
                collection_name=collection,
                payload=payload,
                points=[id],
            )
            return True
        except Exception as e:
            logger.error("set_payload failed for %s/%s: %s", collection, id, e)
            return False

    # ── Internal ───────────────────────────────────────────────────

    def _build_filter(self, filters: Dict[str, Any]) -> Filter:
        """Build Qdrant filter from simple key-value dict."""
        conditions = []
        for key, value in filters.items():
            if isinstance(value, list):
                # OR condition for list values
                or_conditions = [
                    FieldCondition(key=key, match=MatchValue(value=v))
                    for v in value
                ]
                conditions.append(or_conditions)
            else:
                conditions.append(
                    FieldCondition(key=key, match=MatchValue(value=value))
                )

        # Flatten nested lists
        flat_conditions = []
        for cond in conditions:
            if isinstance(cond, list):
                flat_conditions.extend(cond)
            else:
                flat_conditions.append(cond)

        return Filter(must=flat_conditions)


# Singleton
qdrant_store = QdrantStore()

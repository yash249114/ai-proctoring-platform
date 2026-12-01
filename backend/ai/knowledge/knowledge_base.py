"""Knowledge Base for persistent learning resources.

Refactored to delegate all Qdrant operations to the shared qdrant_store singleton.
Legacy collections are managed by qdrant_store.COLLECTIONS.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from ai.rag.embeddings import embedding_service
from ai.rag.qdrant_store import qdrant_store

logger = logging.getLogger(__name__)

_COLLECTIONS = ["learning_resources", "code_patterns", "common_mistakes", "best_practices"]


class KnowledgeBase:
    """Persistent knowledge base for the platform.

    All Qdrant operations delegate to the shared qdrant_store singleton.
    """

    def __init__(self):
        self.embedding_service = embedding_service

    async def index_resource(self, resource: Dict, collection: str = "learning_resources") -> bool:
        """Index a learning resource."""
        if not embedding_service.is_available:
            return False

        text = f"{resource.get('title', '')}: {resource.get('content', '')}"
        embedding = await embedding_service.embed(text)
        if embedding is None:
            return False

        return await qdrant_store.upsert(
            collection,
            resource.get("id", f"res_{datetime.now(timezone.utc).timestamp()}"),
            embedding,
            {
                "title": resource.get("title", ""),
                "content": resource.get("content", ""),
                "topic": resource.get("topic", ""),
                "difficulty": resource.get("difficulty", "medium"),
                "tags": resource.get("tags", []),
                "url": resource.get("url", ""),
                "indexed_at": datetime.now(timezone.utc).isoformat(),
            },
        )

    async def index_code_pattern(self, pattern: Dict) -> bool:
        return await self.index_resource(pattern, "code_patterns")

    async def index_common_mistake(self, mistake: Dict) -> bool:
        return await self.index_resource(mistake, "common_mistakes")

    async def index_best_practice(self, practice: Dict) -> bool:
        return await self.index_resource(practice, "best_practices")

    async def search(
        self,
        query: str,
        collection: str = "learning_resources",
        k: int = 5,
    ) -> List[Dict]:
        """Search the knowledge base."""
        if not embedding_service.is_available:
            return []

        query_embedding = await embedding_service.embed(query)
        if query_embedding is None:
            return []

        results = await qdrant_store.search(collection, query_embedding, limit=k)
        return [
            {"id": r["id"], "score": r["score"], "payload": r["payload"]}
            for r in results
        ]

    async def get_resources_for_topic(self, topic: str, k: int = 10) -> List[Dict]:
        return await self.search(query=topic, collection="learning_resources", k=k)

    async def get_code_patterns_for_topic(self, topic: str, k: int = 5) -> List[Dict]:
        return await self.search(query=topic, collection="code_patterns", k=k)

    async def get_common_mistakes(self, topic: str, k: int = 5) -> List[Dict]:
        return await self.search(query=topic, collection="common_mistakes", k=k)

    async def get_statistics(self) -> Dict:
        stats = {}
        for name in _COLLECTIONS:
            info = await qdrant_store.get_collection_info(name)
            if info:
                stats[name] = info.get("points_count", 0)
            else:
                stats[name] = 0
        return stats


# Singleton instance
knowledge_base = KnowledgeBase()

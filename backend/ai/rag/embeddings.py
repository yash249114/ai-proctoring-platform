"""Embedding service — BGE M3 via sentence-transformers.

Provides dense embeddings for semantic search with:
- Query/passage prefixing (BGE instruction format)
- Normalized vectors for cosine similarity
- Graceful degradation when sentence-transformers is unavailable
"""

from __future__ import annotations

import logging
from typing import List, Optional, Union

from ai.core.config import ai_config

logger = logging.getLogger(__name__)

try:
    from sentence_transformers import SentenceTransformer
    ST_AVAILABLE = True
except ImportError:
    ST_AVAILABLE = False
    logger.warning("sentence-transformers not installed — embeddings disabled")


# BGE instruction prefixes for asymmetric retrieval
QUERY_PREFIX = "Represent this question for searching relevant passages: "
PASSAGE_PREFIX = ""


class EmbeddingService:
    """Unified embedding service using BAAI BGE M3.

    BGE M3 supports 1024-dim dense embeddings.

    Uses instruction prefixes for asymmetric retrieval:
    - Query embedding: "Represent this question for searching relevant passages: <query>"
    - Passage embedding: "<passage>" (no prefix needed for BGE)
    """

    def __init__(
        self,
        model_name: Optional[str] = None,
        device: Optional[str] = None,
    ):
        self.model_name = model_name or ai_config.embedding_model
        self.device = device or ai_config.embedding_device
        self._model: Optional[SentenceTransformer] = None
        self._dimension: int = ai_config.embedding_dimension
        self._initialize()

    def _initialize(self):
        """Load the embedding model."""
        if not ST_AVAILABLE:
            logger.warning("sentence-transformers unavailable, embeddings will return None")
            return

        try:
            self._model = SentenceTransformer(
                self.model_name,
                device=self.device,
            )
            self._dimension = self._model.get_sentence_embedding_dimension()
            logger.info(
                "Loaded embedding model: %s (dim=%d, device=%s)",
                self.model_name,
                self._dimension,
                self.device,
            )
        except Exception as e:
            logger.error("Failed to load embedding model %s: %s", self.model_name, e)
            self._model = None

    @property
    def is_available(self) -> bool:
        return self._model is not None

    @property
    def dimension(self) -> int:
        return self._dimension

    async def embed(
        self,
        text: str,
        as_query: bool = False,
    ) -> Optional[List[float]]:
        """Generate a single dense embedding.

        Args:
            text: Input text.
            as_query: If True, prepends BGE query instruction prefix
                      for asymmetric retrieval (search queries vs documents).

        Returns:
            Normalized embedding vector, or None on failure.
        """
        if not self.is_available:
            return None

        try:
            if as_query:
                text = f"{QUERY_PREFIX}{text}"

            embedding = self._model.encode(
                text,
                normalize_embeddings=True,
                show_progress_bar=False,
            )
            return embedding.tolist()
        except Exception as e:
            logger.error("Embedding failed: %s", e)
            return None

    async def embed_query(self, query: str) -> Optional[List[float]]:
        """Embed a search query with BGE instruction prefix."""
        return await self.embed(query, as_query=True)

    async def embed_passage(self, passage: str) -> Optional[List[float]]:
        """Embed a document/passage without instruction prefix."""
        return await self.embed(passage, as_query=False)

    async def embed_batch(
        self,
        texts: List[str],
        as_query: bool = False,
    ) -> Optional[List[List[float]]]:
        """Generate dense embeddings for multiple texts.

        Args:
            texts: List of input texts.
            as_query: If True, prepends BGE query instruction prefix.

        Returns:
            List of normalized embedding vectors, or None on failure.
        """
        if not self.is_available:
            return None

        if not texts:
            return []

        try:
            if as_query:
                texts = [f"{QUERY_PREFIX}{t}" for t in texts]

            embeddings = self._model.encode(
                texts,
                normalize_embeddings=True,
                show_progress_bar=False,
                batch_size=32,
            )
            return embeddings.tolist()
        except Exception as e:
            logger.error("Batch embedding failed: %s", e)
            return None

    async def embed_with_metadata(
        self, text: str, metadata: Optional[dict] = None
    ) -> Optional[dict]:
        """Embed text and return with metadata for indexing.

        Returns:
            {"text": str, "embedding": list, "metadata": dict}
        """
        embedding = await self.embed(text)
        if embedding is None:
            return None

        return {
            "text": text,
            "embedding": embedding,
            "metadata": metadata or {},
        }


# Singleton
embedding_service = EmbeddingService()

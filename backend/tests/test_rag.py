"""Tests for LLM router, embeddings, Qdrant store, RAG pipeline, and search."""

from unittest.mock import AsyncMock, patch

import pytest

from ai.core.types import ModelTier, RAGContext, SearchResult, TaskType

# ── LLM Router Tests ───────────────────────────────────────────────

class TestLLMRouter:
    def test_singleton(self):
        from ai.llm.router import llm_router as r1
        from ai.llm.router import llm_router as r2
        assert r1 is r2

    def test_task_tier_mapping(self):
        from ai.llm.router import _TASK_TIER_MAP
        assert _TASK_TIER_MAP[TaskType.EVALUATION] == ModelTier.BALANCED
        assert _TASK_TIER_MAP[TaskType.FEEDBACK] == ModelTier.PREMIUM
        assert _TASK_TIER_MAP[TaskType.PROCTORING] == ModelTier.FAST

    def test_fallback_chain(self):
        from ai.llm.router import _FALLBACK_CHAIN
        assert "openrouter" in _FALLBACK_CHAIN[ModelTier.FAST]
        assert "anthropic" in _FALLBACK_CHAIN[ModelTier.BALANCED]

    def test_resolve_model(self):
        from ai.llm.router import llm_router
        model = llm_router._resolve_model("openai", ModelTier.FAST)
        assert model is not None

    def test_resolve_model_unknown_provider(self):
        from ai.llm.router import llm_router
        model = llm_router._resolve_model("nonexistent", ModelTier.FAST)
        assert model is None

    def test_get_available_providers(self):
        from ai.llm.router import llm_router
        providers = llm_router.get_available_providers()
        assert len(providers) == 4
        names = [p["name"] for p in providers]
        assert "openrouter" in names
        assert "openai" in names


# ── Embedding Service Tests ─────────────────────────────────────────

class TestEmbeddingService:
    def test_singleton(self):
        from ai.rag.embeddings import embedding_service as e1
        from ai.rag.embeddings import embedding_service as e2
        assert e1 is e2

    def test_dimension(self):
        from ai.rag.embeddings import embedding_service
        assert embedding_service.dimension > 0

    def test_is_available(self):
        from ai.rag.embeddings import embedding_service
        # May or may not be available depending on installed packages
        assert isinstance(embedding_service.is_available, bool)

    @pytest.mark.asyncio
    async def test_embed_returns_none_when_unavailable(self):
        from ai.rag.embeddings import EmbeddingService
        svc = EmbeddingService.__new__(EmbeddingService)
        svc._model = None
        result = await svc.embed("test")
        assert result is None

    @pytest.mark.asyncio
    async def test_embed_batch_returns_none_when_unavailable(self):
        from ai.rag.embeddings import EmbeddingService
        svc = EmbeddingService.__new__(EmbeddingService)
        svc._model = None
        result = await svc.embed_batch(["test1", "test2"])
        assert result is None

    @pytest.mark.asyncio
    async def test_embed_batch_empty(self):
        from ai.rag.embeddings import EmbeddingService
        svc = EmbeddingService.__new__(EmbeddingService)
        svc._model = True  # non-None to pass is_available check
        result = await svc.embed_batch([])
        assert result == []


# ── Qdrant Store Tests ─────────────────────────────────────────────

@pytest.mark.skipif(not __import__("ai.rag.qdrant_store", fromlist=["x"]).QDRANT_AVAILABLE, reason="qdrant-client not installed")
class TestQdrantStore:
    def test_singleton(self):
        from ai.rag.qdrant_store import qdrant_store as q1
        from ai.rag.qdrant_store import qdrant_store as q2
        assert q1 is q2

    def test_collections_schema(self):
        from ai.rag.qdrant_store import COLLECTIONS
        assert "questions" in COLLECTIONS
        assert "solutions" in COLLECTIONS
        assert "knowledge_base" in COLLECTIONS
        assert "student_profiles" in COLLECTIONS
        assert "performance_history" in COLLECTIONS
        assert "violation_context" in COLLECTIONS
        assert "rubrics" in COLLECTIONS
        assert "interview_sessions" in COLLECTIONS

    def test_build_filter(self):
        from ai.rag.qdrant_store import QdrantStore
        store = QdrantStore.__new__(QdrantStore)
        f = store._build_filter({"difficulty": "hard"})
        assert f is not None

    def test_build_filter_list(self):
        from ai.rag.qdrant_store import QdrantStore
        store = QdrantStore.__new__(QdrantStore)
        f = store._build_filter({"tags": ["python", "algorithms"]})
        assert f is not None


# ── RAG Pipeline Tests ─────────────────────────────────────────────

class TestRAGPipeline:
    def test_singleton(self):
        from ai.rag.pipeline import rag_pipeline as r1
        from ai.rag.pipeline import rag_pipeline as r2
        assert r1 is r2

    @pytest.mark.asyncio
    async def test_retrieve_for_evaluation(self):
        from ai.rag.pipeline import RAGPipeline
        with patch("ai.rag.pipeline.qdrant_store") as mock_store, \
             patch("ai.rag.pipeline.embedding_service") as mock_emb:
            mock_emb.embed_query = AsyncMock(return_value=None)
            mock_store.search = AsyncMock(return_value=[])

            pipeline = RAGPipeline.__new__(RAGPipeline)
            ctx = await pipeline.retrieve_for_evaluation(
                question={"title": "Test", "description": "Desc"},
                student_answer="code here",
            )
            assert isinstance(ctx, RAGContext)


# ── Semantic Search Tests ───────────────────────────────────────────

class TestSemanticSearch:
    def test_singleton(self):
        from ai.rag.search import semantic_search as s1
        from ai.rag.search import semantic_search as s2
        assert s1 is s2

    def test_rank_results(self):
        from ai.rag.search import SemanticSearch
        search = SemanticSearch.__new__(SemanticSearch)
        results = [
            SearchResult(id="a", score=0.5, collection="test"),
            SearchResult(id="b", score=0.9, collection="test"),
            SearchResult(id="a", score=0.95, collection="test"),  # Duplicate
            SearchResult(id="c", score=0.7, collection="test"),
        ]
        ranked = search._rank_results(results, limit=10)
        assert len(ranked) == 3  # Deduplicated
        assert ranked[0].id == "a"  # 'a' has highest normalized score (0.95 → 1.0)
        assert ranked[1].id == "b"  # 'b' has second highest (0.9 → ~0.89)

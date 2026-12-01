"""RAG retrieval pipeline — assemble context for generation.

Combines semantic search with metadata filters to build
RAGContext objects ready for prompt injection.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from ai.core.types import RAGContext, SearchResult
from ai.rag.embeddings import embedding_service
from ai.rag.qdrant_store import qdrant_store

logger = logging.getLogger(__name__)


class RAGPipeline:
    """RAG retrieval pipeline.

    Orchestrates embedding → search → context assembly.
    Each method returns an RAGContext ready for prompt injection.
    """

    async def retrieve_for_evaluation(
        self,
        question: Dict[str, Any],
        student_answer: str,
        student_id: Optional[str] = None,
        k_similar: int = 3,
        k_solutions: int = 3,
        k_knowledge: int = 2,
    ) -> RAGContext:
        """Build RAG context for code evaluation.

        Retrieves:
        1. Similar questions (for difficulty calibration)
        2. Reference solutions (for comparison)
        3. Knowledge articles (for domain context)
        4. Student history (for personalized grading, if available)
        """
        query = f"{question.get('title', '')} {question.get('description', '')}"
        query_embedding = await embedding_service.embed_query(query)

        ctx = RAGContext(question_context=query)

        if query_embedding is None:
            return ctx

        # Similar questions
        similar = await qdrant_store.search(
            "questions", query_embedding, limit=k_similar
        )
        ctx.similar_questions = [
            SearchResult(id=r["id"], score=r["score"], payload=r["payload"])
            for r in similar
        ]

        # Reference solutions
        sol_query = f"{question.get('title', '')} {student_answer[:300]}"
        sol_embedding = await embedding_service.embed_query(sol_query)
        if sol_embedding:
            solutions = await qdrant_store.search(
                "solutions", sol_embedding, limit=k_solutions
            )
            ctx.reference_solutions = [
                SearchResult(id=r["id"], score=r["score"], payload=r["payload"])
                for r in solutions
            ]

        # Knowledge articles
        knowledge = await qdrant_store.search(
            "knowledge_base", query_embedding, limit=k_knowledge
        )
        ctx.knowledge_articles = [
            SearchResult(id=r["id"], score=r["score"], payload=r["payload"])
            for r in knowledge
        ]

        # Student history
        if student_id:
            history_embedding = await embedding_service.embed_query(
                f"student {student_id} performance {query}"
            )
            if history_embedding:
                history = await qdrant_store.search(
                    "performance_history",
                    history_embedding,
                    limit=5,
                    filters={"student_id": student_id},
                )
                ctx.student_history = [
                    SearchResult(id=r["id"], score=r["score"], payload=r["payload"])
                    for r in history
                ]

        return ctx

    async def retrieve_for_tutoring(
        self,
        topic: str,
        student_id: Optional[str] = None,
        skill_level: str = "intermediate",
        k_knowledge: int = 5,
        k_questions: int = 3,
    ) -> RAGContext:
        """Build RAG context for tutoring interactions."""
        query_embedding = await embedding_service.embed_query(topic)
        ctx = RAGContext(question_context=topic)

        if query_embedding is None:
            return ctx

        # Knowledge articles
        knowledge = await qdrant_store.search(
            "knowledge_base", query_embedding, limit=k_knowledge
        )
        ctx.knowledge_articles = [
            SearchResult(id=r["id"], score=r["score"], payload=r["payload"])
            for r in knowledge
        ]

        # Relevant questions for practice
        questions = await qdrant_store.search(
            "questions", query_embedding, limit=k_questions
        )
        ctx.similar_questions = [
            SearchResult(id=r["id"], score=r["score"], payload=r["payload"])
            for r in questions
        ]

        # Student profile for personalization
        if student_id:
            profile_results = await qdrant_store.retrieve(
                "student_profiles", [student_id]
            )
            if profile_results:
                ctx.student_history = [
                    SearchResult(
                        id=student_id,
                        score=1.0,
                        payload=profile_results[0].get("payload", {}),
                    )
                ]

        return ctx

    async def retrieve_for_interview(
        self,
        target_role: str,
        experience_level: str,
        previous_questions: List[str],
        k_questions: int = 3,
    ) -> RAGContext:
        """Build RAG context for interview sessions."""
        query = f"{target_role} {experience_level} technical interview"
        query_embedding = await embedding_service.embed_query(query)
        ctx = RAGContext(question_context=query)

        if query_embedding is None:
            return ctx

        questions = await qdrant_store.search(
            "questions", query_embedding, limit=k_questions
        )
        ctx.similar_questions = [
            SearchResult(id=r["id"], score=r["score"], payload=r["payload"])
            for r in questions
        ]

        return ctx

    async def retrieve_for_grading(
        self,
        question: Dict[str, Any],
        rubric_id: Optional[str] = None,
    ) -> RAGContext:
        """Build RAG context for grading with rubrics."""
        query = f"{question.get('title', '')} {question.get('description', '')}"
        query_embedding = await embedding_service.embed_query(query)
        ctx = RAGContext(question_context=query)

        if query_embedding is None:
            return ctx

        # Retrieve rubric
        if rubric_id:
            rubric_results = await qdrant_store.retrieve("rubrics", [rubric_id])
            if rubric_results:
                ctx.rubric_context = str(rubric_results[0].get("payload", {}))
        else:
            # Search for applicable rubric
            rubrics = await qdrant_store.search(
                "rubrics", query_embedding, limit=1
            )
            if rubrics:
                ctx.rubric_context = str(rubrics[0].get("payload", {}))

        return ctx

    async def semantic_search(
        self,
        query: str,
        collection: str = "knowledge_base",
        limit: int = 10,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[SearchResult]:
        """General-purpose semantic search across any collection."""
        query_embedding = await embedding_service.embed_query(query)
        if query_embedding is None:
            return []

        results = await qdrant_store.search(
            collection, query_embedding, limit=limit, filters=filters
        )
        return [
            SearchResult(
                id=r["id"],
                score=r["score"],
                payload=r["payload"],
                collection=collection,
            )
            for r in results
        ]


# Singleton
rag_pipeline = RAGPipeline()

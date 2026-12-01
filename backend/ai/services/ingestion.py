"""Knowledge ingestion pipeline — index documents into Qdrant.

Handles chunking, embedding, and storing of:
- Questions and solutions
- Learning materials
- Rubrics and grading criteria
- Student performance data
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from ai.core.config import ai_config
from ai.core.utils import chunk_text, generate_record_id
from ai.rag.embeddings import embedding_service
from ai.rag.qdrant_store import qdrant_store

logger = logging.getLogger(__name__)


class IngestionPipeline:
    """Pipeline for ingesting documents into the vector store.

    Usage:
        pipeline = IngestionPipeline()
        await pipeline.ingest_question(question_dict)
        await pipeline.ingest_knowledge_base(articles)
    """

    # ── Question Ingestion ─────────────────────────────────────────

    async def ingest_question(self, question: Dict[str, Any]) -> bool:
        """Index a question for semantic search.

        Question payload stored:
            title, description, type, difficulty, tags,
            constraints, sample_input, sample_output, explanation
        """
        text = f"{question.get('title', '')}: {question.get('description', '')}"
        embedding = await embedding_service.embed(text)
        if embedding is None:
            return False

        qid = question.get("id") or question.get("_id") or generate_record_id("q", text)
        payload = {
            "title": question.get("title", ""),
            "description": question.get("description", ""),
            "type": question.get("type", ""),
            "difficulty": question.get("difficulty", "medium"),
            "tags": question.get("tags", []),
            "constraints": question.get("constraints", ""),
            "sample_input": question.get("sample_input", ""),
            "sample_output": question.get("sample_output", ""),
            "explanation": question.get("explanation", ""),
            "company_id": question.get("company_id", ""),
            "ingested_at": datetime.now(timezone.utc).isoformat(),
        }

        return await qdrant_store.upsert("questions", qid, embedding, payload)

    async def ingest_questions_batch(self, questions: List[Dict[str, Any]]) -> int:
        """Index multiple questions. Returns count of successfully indexed."""
        texts = [
            f"{q.get('title', '')}: {q.get('description', '')}"
            for q in questions
        ]
        embeddings = await embedding_service.embed_batch(texts)
        if embeddings is None:
            return 0

        points = []
        for q, emb in zip(questions, embeddings):
            qid = q.get("id") or q.get("_id") or generate_record_id("q", str(q))
            payload = {
                "title": q.get("title", ""),
                "description": q.get("description", ""),
                "type": q.get("type", ""),
                "difficulty": q.get("difficulty", "medium"),
                "tags": q.get("tags", []),
                "constraints": q.get("constraints", ""),
                "sample_input": q.get("sample_input", ""),
                "sample_output": q.get("sample_output", ""),
                "explanation": q.get("explanation", ""),
                "company_id": q.get("company_id", ""),
                "ingested_at": datetime.now(timezone.utc).isoformat(),
            }
            points.append({"id": qid, "vector": emb, "payload": payload})

        success = await qdrant_store.upsert_batch("questions", points)
        return len(points) if success else 0

    # ── Solution Ingestion ─────────────────────────────────────────

    async def ingest_solution(
        self,
        question_id: str,
        solution: Dict[str, Any],
    ) -> bool:
        """Index a reference solution for a question."""
        text = (
            f"{solution.get('approach', '')}: {solution.get('code', '')}"
        )
        embedding = await embedding_service.embed(text)
        if embedding is None:
            return False

        sid = generate_record_id("sol", f"{question_id}_{solution.get('approach', '')}")
        payload = {
            "question_id": question_id,
            "approach": solution.get("approach", ""),
            "code": solution.get("code", ""),
            "explanation": solution.get("explanation", ""),
            "time_complexity": solution.get("time_complexity", ""),
            "space_complexity": solution.get("space_complexity", ""),
            "language": solution.get("language", "python"),
            "ingested_at": datetime.now(timezone.utc).isoformat(),
        }

        return await qdrant_store.upsert("solutions", sid, embedding, payload)

    # ── Knowledge Base Ingestion ───────────────────────────────────

    async def ingest_knowledge_article(
        self,
        article: Dict[str, Any],
        collection: str = "knowledge_base",
    ) -> bool:
        """Index a knowledge base article.

        Articles are chunked for long content to improve retrieval.
        """
        title = article.get("title", "")
        content = article.get("content", "")

        # Chunk long content
        chunks = chunk_text(content, chunk_size=512, overlap=50) if content else [""]

        for i, chunk in enumerate(chunks):
            text = f"{title}: {chunk}" if i == 0 else f"{title} (part {i + 1}): {chunk}"
            embedding = await embedding_service.embed(text)
            if embedding is None:
                continue

            aid = article.get("id") or generate_record_id("kb", f"{title}_{i}")
            payload = {
                "title": title,
                "content": chunk,
                "full_content": content if i == 0 else "",
                "topic": article.get("topic", ""),
                "difficulty": article.get("difficulty", "medium"),
                "tags": article.get("tags", []),
                "url": article.get("url", ""),
                "chunk_index": i,
                "total_chunks": len(chunks),
                "ingested_at": datetime.now(timezone.utc).isoformat(),
            }

            await qdrant_store.upsert(collection, aid, embedding, payload)

        return True

    async def ingest_knowledge_batch(
        self,
        articles: List[Dict[str, Any]],
        collection: str = "knowledge_base",
    ) -> int:
        """Index multiple knowledge articles. Returns count."""
        count = 0
        for article in articles:
            if await self.ingest_knowledge_article(article, collection):
                count += 1
        return count

    # ── Rubric Ingestion ───────────────────────────────────────────

    async def ingest_rubric(self, rubric: Dict[str, Any]) -> bool:
        """Index a grading rubric."""
        text = f"{rubric.get('name', '')}: {rubric.get('description', '')}"
        embedding = await embedding_service.embed(text)
        if embedding is None:
            return False

        rid = rubric.get("id") or generate_record_id("rubric", rubric.get("name", ""))
        payload = {
            "name": rubric.get("name", ""),
            "description": rubric.get("description", ""),
            "criteria": rubric.get("criteria", []),
            "weights": rubric.get("weights", {}),
            "ingested_at": datetime.now(timezone.utc).isoformat(),
        }

        return await qdrant_store.upsert("rubrics", rid, embedding, payload)

    # ── Student Profile Ingestion ──────────────────────────────────

    async def ingest_student_profile(
        self,
        student_id: str,
        profile: Dict[str, Any],
    ) -> bool:
        """Index a student profile for personalized retrieval."""
        text = (
            f"Student {profile.get('name', student_id)}: "
            f"Strengths: {', '.join(profile.get('strengths', []))}. "
            f"Weaknesses: {', '.join(profile.get('weaknesses', []))}. "
            f"Mastered: {', '.join(profile.get('topics_mastered', []))}. "
            f"To improve: {', '.join(profile.get('topics_to_improve', []))}"
        )
        embedding = await embedding_service.embed(text)
        if embedding is None:
            return False

        payload = {
            "student_id": student_id,
            "name": profile.get("name", ""),
            "strengths": profile.get("strengths", []),
            "weaknesses": profile.get("weaknesses", []),
            "topics_mastered": profile.get("topics_mastered", []),
            "topics_to_improve": profile.get("topics_to_improve", []),
            "learning_style": profile.get("learning_style", ""),
            "ingested_at": datetime.now(timezone.utc).isoformat(),
        }

        return await qdrant_store.upsert("student_profiles", student_id, embedding, payload)

    # ── Performance History Ingestion ──────────────────────────────

    async def ingest_performance_record(
        self,
        student_id: str,
        record: Dict[str, Any],
    ) -> bool:
        """Index a student performance record."""
        text = (
            f"Student {student_id} performance on "
            f"{record.get('assessment_title', 'assessment')}: "
            f"Score {record.get('score', 0)}. "
            f"Topics: {', '.join(record.get('topics', []))}. "
            f"Weak areas: {', '.join(record.get('weak_areas', []))}"
        )
        embedding = await embedding_service.embed(text)
        if embedding is None:
            return False

        rid = generate_record_id("perf", f"{student_id}_{record.get('assessment_id', '')}")
        payload = {
            "student_id": student_id,
            "assessment_id": record.get("assessment_id", ""),
            "assessment_title": record.get("assessment_title", ""),
            "score": record.get("score", 0),
            "topics": record.get("topics", []),
            "weak_areas": record.get("weak_areas", []),
            "time_taken": record.get("time_taken", 0),
            "ingested_at": datetime.now(timezone.utc).isoformat(),
        }

        return await qdrant_store.upsert("performance_history", rid, embedding, payload)

    # ── Violation Context Ingestion ────────────────────────────────

    async def ingest_violation_context(
        self,
        violation: Dict[str, Any],
    ) -> bool:
        """Index a proctoring violation for pattern analysis."""
        text = (
            f"Violation type: {violation.get('event_type', '')}. "
            f"Reason: {violation.get('reason', '')}. "
            f"Context: {violation.get('context', '')}"
        )
        embedding = await embedding_service.embed(text)
        if embedding is None:
            return False

        vid = generate_record_id("viol", violation.get("event_type", ""))
        payload = {
            "event_type": violation.get("event_type", ""),
            "reason": violation.get("reason", ""),
            "context": violation.get("context", ""),
            "severity": violation.get("severity", "low"),
            "ingested_at": datetime.now(timezone.utc).isoformat(),
        }

        return await qdrant_store.upsert("violation_context", vid, embedding, payload)


    # ── Interview Session Ingestion ─────────────────────────────

    async def ingest_interview_session(
        self,
        session: Dict[str, Any],
    ) -> bool:
        """Index an interview session transcript for retrieval."""
        text = (
            f"Interview: {session.get('target_role', '')} "
            f"({session.get('experience_level', '')}). "
            f"Questions: {'; '.join(session.get('questions', []))}. "
            f"Feedback: {session.get('feedback', '')}"
        )
        embedding = await embedding_service.embed(text)
        if embedding is None:
            return False

        sid = session.get("id") or generate_record_id("int", session.get("target_role", ""))
        payload = {
            "target_role": session.get("target_role", ""),
            "experience_level": session.get("experience_level", ""),
            "questions": session.get("questions", []),
            "transcript": session.get("transcript", ""),
            "feedback": session.get("feedback", ""),
            "score": session.get("score", 0),
            "ingested_at": datetime.now(timezone.utc).isoformat(),
        }

        return await qdrant_store.upsert("interview_sessions", sid, embedding, payload)

# Singleton
ingestion_pipeline = IngestionPipeline()

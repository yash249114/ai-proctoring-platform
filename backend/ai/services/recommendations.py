"""Personalized recommendation engine — adaptive learning paths.

Analyzes student performance to generate:
- Weakness detection
- Learning path recommendations
- Topic prioritization
- Resource suggestions
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from ai.core.types import TaskType, StudentProfile
from ai.llm.router import llm_router
from ai.rag.pipeline import rag_pipeline
from ai.rag.qdrant_store import qdrant_store
from ai.observability.metrics import metrics

logger = logging.getLogger(__name__)


class RecommendationEngine:
    """Personalized recommendation engine.

    Analyzes student history from Qdrant to generate
    adaptive learning recommendations.
    """

    async def detect_weaknesses(
        self,
        student_id: str,
        min_records: int = 3,
    ) -> Dict[str, Any]:
        """Detect student weaknesses from performance history.

        Args:
            student_id: Student ID.
            min_records: Minimum records needed for analysis.

        Returns:
            Dict with weak_topics, weak_skills, confidence, recommendations.
        """
        # Retrieve performance history
        history = await self._get_performance_history(student_id)

        if len(history) < min_records:
            return {
                "weak_topics": [],
                "weak_skills": [],
                "confidence": 0.0,
                "recommendations": ["Need more assessment data for analysis"],
                "records_analyzed": len(history),
            }

        # Aggregate weak areas
        topic_scores: Dict[str, List[float]] = {}
        weak_area_counts: Dict[str, int] = {}

        for record in history:
            payload = record.get("payload", {})
            score = payload.get("score", 0)
            topics = payload.get("topics", [])
            weak_areas = payload.get("weak_areas", [])

            for topic in topics:
                if topic not in topic_scores:
                    topic_scores[topic] = []
                topic_scores[topic].append(score)

            for area in weak_areas:
                weak_area_counts[area] = weak_area_counts.get(area, 0) + 1

        # Identify weak topics (avg score < 60)
        weak_topics = []
        for topic, scores in topic_scores.items():
            avg = sum(scores) / len(scores) if scores else 0
            if avg < 60:
                weak_topics.append({"topic": topic, "avg_score": round(avg, 1)})

        weak_topics.sort(key=lambda x: x["avg_score"])

        # Identify weak skills by frequency
        weak_skills = sorted(
            weak_area_counts.items(),
            key=lambda x: x[1],
            reverse=True,
        )

        confidence = min(len(history) / 10, 1.0)

        recommendations = await self._generate_recommendations(
            student_id=student_id,
            weak_topics=[t["topic"] for t in weak_topics[:5]],
            weak_skills=[s[0] for s in weak_skills[:5]],
        )

        metrics.increment("recommendations.detect_weaknesses")
        return {
            "weak_topics": [t["topic"] for t in weak_topics[:5]],
            "weak_skills": [s[0] for s in weak_skills[:5]],
            "topic_details": weak_topics[:5],
            "skill_details": [{"skill": s[0], "count": s[1]} for s in weak_skills[:5]],
            "confidence": round(confidence, 2),
            "recommendations": recommendations,
            "records_analyzed": len(history),
        }

    async def generate_learning_path(
        self,
        student_id: str,
        target_topics: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Generate a personalized learning path.

        Args:
            student_id: Student ID.
            target_topics: Specific topics to focus on.

        Returns:
            Dict with ordered topics, estimated time, resources.
        """
        weaknesses = await self.detect_weaknesses(student_id)
        weak_topics = weaknesses.get("weak_topics", [])

        if target_topics:
            topics_to_cover = target_topics
        else:
            topics_to_cover = weak_topics

        if not topics_to_cover:
            return {
                "topics": [],
                "estimated_time_minutes": 0,
                "message": "No weak areas detected. Great job!",
            }

        # Get resources for each topic
        learning_path = []
        total_time = 0

        for topic in topics_to_cover:
            resources = await rag_pipeline.semantic_search(
                query=topic,
                collections=["knowledge_base"],
                limit=3,
            )

            practice_questions = await rag_pipeline.semantic_search(
                query=topic,
                collections=["questions"],
                limit=3,
            )

            topic_time = 30  # Base time per topic
            if practice_questions:
                topic_time += len(practice_questions) * 15

            learning_path.append({
                "topic": topic,
                "priority": weak_topics.index(topic) + 1 if topic in weak_topics else len(topics_to_cover),
                "estimated_time_minutes": topic_time,
                "resources": [
                    {"title": r.payload.get("title", ""), "score": r.score}
                    for r in resources
                ],
                "practice_questions": [
                    {"title": q.payload.get("title", ""), "difficulty": q.payload.get("difficulty", "")}
                    for q in practice_questions
                ],
            })
            total_time += topic_time

        metrics.increment("recommendations.generate_learning_path")
        return {
            "student_id": student_id,
            "topics": learning_path,
            "estimated_time_minutes": total_time,
            "total_topics": len(learning_path),
        }

    async def get_recommendations(
        self,
        student_id: str,
        context: str = "",
    ) -> Dict[str, Any]:
        """Get comprehensive personalized recommendations.

        Args:
            student_id: Student ID.
            context: Additional context for recommendations.

        Returns:
            Dict with weaknesses, learning path, next_steps.
        """
        weaknesses = await self.detect_weaknesses(student_id)
        learning_path = await self.generate_learning_path(student_id)

        # Get student profile
        profile = await self._get_student_profile(student_id)

        return {
            "student_id": student_id,
            "profile": profile,
            "weaknesses": weaknesses,
            "learning_path": learning_path,
            "next_steps": weaknesses.get("recommendations", []),
        }

    async def _get_performance_history(
        self,
        student_id: str,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Retrieve student performance history from Qdrant."""
        results = await qdrant_store.scroll(
            "performance_history",
            filters={"student_id": student_id},
            limit=limit,
        )
        return results.get("points", [])

    async def _get_student_profile(
        self,
        student_id: str,
    ) -> Optional[Dict[str, Any]]:
        """Retrieve student profile from Qdrant."""
        results = await qdrant_store.retrieve("student_profiles", [student_id])
        if results:
            return results[0].get("payload")
        return None

    async def _generate_recommendations(
        self,
        student_id: str,
        weak_topics: List[str],
        weak_skills: List[str],
    ) -> List[str]:
        """Generate actionable recommendations using LLM."""
        if not weak_topics and not weak_skills:
            return ["Continue practicing to maintain your current level!"]

        prompt = f"""Generate 3-5 actionable learning recommendations for this student.

WEAK TOPICS: {', '.join(weak_topics) if weak_topics else 'none'}
WEAK SKILLS: {', '.join(weak_skills) if weak_skills else 'none'}

Return a JSON array of recommendation strings.
Example: ["Practice linked list problems daily", "Review recursion fundamentals"]"""

        try:
            result = await llm_router.complete_json(
                task=TaskType.TUTORING,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.4,
                max_tokens=300,
            )
            if isinstance(result, list):
                return result
            return result.get("recommendations", ["Focus on weak areas identified"])
        except Exception:
            return [f"Focus on improving: {', '.join(weak_topics[:3])}"]


# Singleton
recommendation_engine = RecommendationEngine()

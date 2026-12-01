"""Student Profile Manager for personalized learning.

Refactored to delegate all Qdrant operations to the shared qdrant_store singleton.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from ai.rag.embeddings import embedding_service
from ai.rag.qdrant_store import qdrant_store

logger = logging.getLogger(__name__)


class StudentProfileManager:
    """Manage student profiles for personalized feedback.

    All Qdrant operations delegate to the shared qdrant_store singleton.
    """

    def __init__(self):
        self.embedding_service = embedding_service

    async def create_or_update_profile(self, student_id: str, profile_data: Dict) -> bool:
        """Create or update student profile."""
        if not embedding_service.is_available:
            return False

        text = self._profile_to_text(profile_data)
        embedding = await embedding_service.embed(text)
        if embedding is None:
            return False

        return await qdrant_store.upsert(
            "student_profiles",
            student_id,
            embedding,
            {
                "student_id": student_id,
                "name": profile_data.get("name", ""),
                "strengths": profile_data.get("strengths", []),
                "weaknesses": profile_data.get("weaknesses", []),
                "topics_mastered": profile_data.get("topics_mastered", []),
                "topics_to_improve": profile_data.get("topics_to_improve", []),
                "learning_style": profile_data.get("learning_style", ""),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            },
        )

    async def add_performance_record(self, student_id: str, performance: Dict) -> bool:
        """Add a performance record."""
        if not embedding_service.is_available:
            return False

        text = (
            f"Student {student_id} performance: "
            f"Assessment: {performance.get('assessment_title', 'N/A')} "
            f"Score: {performance.get('score', 0)} "
            f"Topics: {', '.join(performance.get('topics', []))} "
            f"Time taken: {performance.get('time_taken', 0)} minutes"
        )
        embedding = await embedding_service.embed(text)
        if embedding is None:
            return False

        record_id = f"{student_id}_{datetime.now(timezone.utc).timestamp()}"

        return await qdrant_store.upsert(
            "performance_history",
            record_id,
            embedding,
            {
                "student_id": student_id,
                "assessment_id": performance.get("assessment_id", ""),
                "assessment_title": performance.get("assessment_title", ""),
                "score": performance.get("score", 0),
                "topics": performance.get("topics", []),
                "time_taken": performance.get("time_taken", 0),
                "weak_areas": performance.get("weak_areas", []),
                "recorded_at": datetime.now(timezone.utc).isoformat(),
            },
        )

    async def get_student_profile(self, student_id: str) -> Optional[Dict]:
        """Get student profile."""
        results = await qdrant_store.retrieve("student_profiles", [student_id])
        if results:
            return results[0].get("payload")
        return None

    async def get_student_history(self, student_id: str, k: int = 10) -> List[Dict]:
        """Get student performance history."""
        results = await qdrant_store.scroll(
            "performance_history",
            filters={"student_id": student_id},
            limit=k,
        )
        return [
            {"id": p["id"], "payload": p["payload"]}
            for p in results.get("points", [])
        ]

    async def analyze_weaknesses(self, student_id: str) -> Dict:
        """Analyze student weaknesses."""
        history = await self.get_student_history(student_id, k=20)
        if not history:
            return {"weak_topics": [], "weak_skills": [], "recommendations": []}

        weak_topics = {}
        for record in history:
            for area in record.get("payload", {}).get("weak_areas", []):
                weak_topics[area] = weak_topics.get(area, 0) + 1

        sorted_weak = sorted(weak_topics.items(), key=lambda x: x[1], reverse=True)
        return {
            "weak_topics": [t for t, _ in sorted_weak[:5]],
            "weak_skills": [],
            "recommendations": [f"Focus on improving {t}" for t, _ in sorted_weak[:3]],
        }

    async def generate_learning_path(self, student_id: str) -> Dict:
        """Generate personalized learning path."""
        profile = await self.get_student_profile(student_id)
        weaknesses = await self.analyze_weaknesses(student_id)

        if not profile:
            return {"topics": [], "resources": [], "estimated_time": 0}

        learning_path = {
            "student_id": student_id,
            "topics": weaknesses.get("weak_topics", []),
            "resources": [],
            "estimated_time": len(weaknesses.get("weak_topics", [])) * 60,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        if embedding_service.is_available:
            text = f"Learning path for {student_id}: {', '.join(learning_path['topics'])}"
            embedding = await embedding_service.embed(text)
            if embedding:
                await qdrant_store.upsert(
                    "learning_paths",
                    f"path_{student_id}",
                    embedding,
                    learning_path,
                )

        return learning_path

    @staticmethod
    def _profile_to_text(profile: Dict) -> str:
        parts = [
            f"Student: {profile.get('name', 'Unknown')}",
            f"Strengths: {', '.join(profile.get('strengths', []))}",
            f"Weaknesses: {', '.join(profile.get('weaknesses', []))}",
            f"Mastered: {', '.join(profile.get('topics_mastered', []))}",
            f"To Improve: {', '.join(profile.get('topics_to_improve', []))}",
            f"Learning Style: {profile.get('learning_style', 'Unknown')}",
        ]
        return " | ".join(parts)


# Singleton instance
student_profile_manager = StudentProfileManager()

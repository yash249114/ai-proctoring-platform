"""Adaptive Learning Engine — knowledge state tracking, spaced repetition, study planning.

Integrates with the knowledge graph, recommendation engine, and tutor agent
to provide personalized adaptive learning experiences.
"""

from __future__ import annotations

import logging
import math
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from ai.core.types import SearchResult, TaskType
from ai.knowledge.knowledge_graph import knowledge_graph
from ai.llm.router import llm_router
from ai.observability.metrics import metrics
from ai.rag.hybrid_search import hybrid_search
from ai.rag.qdrant_store import qdrant_store

logger = logging.getLogger(__name__)

# ── Constants ──────────────────────────────────────────────────────

DEFAULT_EASE_FACTOR = 2.5
MIN_EASE_FACTOR = 1.3
MASTERY_THRESHOLD = 0.85
REVIEW_THRESHOLD = 0.6
INITIAL_INTERVAL_HOURS = 4
MAX_INTERVAL_DAYS = 180

# ── Knowledge State ────────────────────────────────────────────────


class KnowledgeState:
    """Tracks per-topic mastery and spaced repetition parameters.

    Uses a bayesian-like model:
      mastery = mastery + learning_rate * (score/100 - mastery)
    This smooths out noisy single-assessment scores while trending
    toward actual ability over multiple data points.
    """

    def __init__(self, learning_rate: float = 0.3):
        self.learning_rate = learning_rate

    async def get_state(
        self,
        student_id: str,
        topic: str,
    ) -> Dict[str, Any]:
        """Get current knowledge state for a student/topic pair."""
        results = await qdrant_store.scroll(
            "student_profiles",
            filters={"student_id": student_id},
            limit=1,
        )
        if not results.get("points"):
            return self._default_state(topic)

        payload = results["points"][0].get("payload", {})
        topics = payload.get("knowledge_state", {})
        return topics.get(topic, self._default_state(topic))

    async def get_all_states(self, student_id: str) -> Dict[str, Dict[str, Any]]:
        """Get all topic knowledge states for a student."""
        results = await qdrant_store.scroll(
            "student_profiles",
            filters={"student_id": student_id},
            limit=1,
        )
        if not results.get("points"):
            return {}

        payload = results["points"][0].get("payload", {})
        return payload.get("knowledge_state", {})

    async def update(
        self,
        student_id: str,
        topic: str,
        score: float,
        time_spent_minutes: float = 0.0,
        was_hinted: bool = False,
    ) -> Dict[str, Any]:
        """Update knowledge state after an assessment.

        Args:
            student_id: Student identifier.
            topic: Topic assessed.
            score: Score out of 100.
            time_spent_minutes: Time spent on assessment.
            was_hinted: Whether the student needed a hint.

        Returns:
            Updated state dict for this topic.
        """
        state = await self.get_state(student_id, topic)
        mastery = state.get("mastery", 0.0)
        attempts = state.get("attempts", 0)
        avg_score = state.get("avg_score", 0.0)

        # Bayesian-like mastery update
        effective_score = score
        if was_hinted:
            effective_score *= 0.85
        if time_spent_minutes > 60:
            effective_score *= 0.95

        mastery = mastery + self.learning_rate * (effective_score / 100 - mastery)
        mastery = max(0.0, min(1.0, mastery))

        avg_score = (avg_score * attempts + score) / (attempts + 1)

        # Spaced repetition update
        ease = state.get("ease_factor", DEFAULT_EASE_FACTOR)
        interval = state.get("interval_hours", INITIAL_INTERVAL_HOURS)
        last_review = state.get("last_reviewed_at")

        if score >= 80:
            quality = 4 if score >= 95 else 3
        elif score >= 60:
            quality = 2
        else:
            quality = 1

        ease = max(
            MIN_EASE_FACTOR,
            ease + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02)),
        )

        if quality >= 3:
            interval *= ease
        elif quality == 2:
            pass
        else:
            interval = INITIAL_INTERVAL_HOURS

        interval = min(interval, MAX_INTERVAL_DAYS * 24)

        now = datetime.now(timezone.utc)
        next_review = now + timedelta(hours=interval)

        updated = {
            "topic": topic,
            "mastery": round(mastery, 4),
            "avg_score": round(avg_score, 1),
            "attempts": attempts + 1,
            "last_score": score,
            "ease_factor": round(ease, 2),
            "interval_hours": round(interval, 1),
            "last_reviewed_at": now.isoformat(),
            "next_review_at": next_review.isoformat(),
            "needs_review": mastery < REVIEW_THRESHOLD,
        }

        await self._persist(student_id, topic, updated)
        metrics.increment("adaptive_learning.state_update")
        return updated

    async def _persist(self, student_id: str, topic: str, state: Dict[str, Any]):
        """Persist updated state to Qdrant student profile using payload update."""
        results = await qdrant_store.scroll(
            "student_profiles",
            filters={"student_id": student_id},
            limit=1,
        )

        if results.get("points"):
            existing = results["points"][0]
            payload = dict(existing.get("payload", {}))
            knowledge_state = dict(payload.get("knowledge_state", {}))
            knowledge_state[topic] = state
            payload["knowledge_state"] = knowledge_state
            payload["updated_at"] = datetime.now(timezone.utc).isoformat()

            await qdrant_store.set_payload(
                "student_profiles",
                existing["id"],
                payload,
            )
        else:
            logger.debug("No profile found for student %s, skipping persist", student_id)

    def _default_state(self, topic: str) -> Dict[str, Any]:
        return {
            "topic": topic,
            "mastery": 0.0,
            "avg_score": 0.0,
            "attempts": 0,
            "last_score": 0.0,
            "ease_factor": DEFAULT_EASE_FACTOR,
            "interval_hours": INITIAL_INTERVAL_HOURS,
            "last_reviewed_at": None,
            "next_review_at": None,
            "needs_review": True,
        }


# ── Spaced Repetition ──────────────────────────────────────────────


class SpacedRepetitionScheduler:
    """Determines optimal review order using spaced repetition."""

    async def get_review_queue(
        self,
        student_id: str,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """Get topics due for review, sorted by priority.

        Priority = urgency (how overdue) × importance (low mastery).
        """
        states = await knowledge_state.get_all_states(student_id)
        now = datetime.now(timezone.utc)

        queue = []
        for topic, state in states.items():
            next_review = state.get("next_review_at")
            mastery = state.get("mastery", 0.0)

            if next_review:
                review_time = datetime.fromisoformat(next_review)
                hours_overdue = (now - review_time).total_seconds() / 3600
                urgency = max(0, hours_overdue) / 24 + 1
            else:
                urgency = 1.0

            importance = 1.0 - mastery
            priority = urgency * importance

            if mastery < MASTERY_THRESHOLD:
                queue.append({
                    "topic": topic,
                    "mastery": mastery,
                    "priority": round(priority, 4),
                    "urgency_days": round(max(0, hours_overdue) / 24, 1) if state.get("next_review_at") else 0,
                    "state": state,
                })

        queue.sort(key=lambda x: x["priority"], reverse=True)
        return queue[:limit]

    async def get_due_count(self, student_id: str) -> int:
        """Count topics due for review."""
        queue = await self.get_review_queue(student_id, limit=1000)
        return len([q for q in queue if q["urgency_days"] >= 0])


# ── Adaptive Study Planner ─────────────────────────────────────────


class AdaptiveStudyPlanner:
    """Generates personalized study plans using knowledge graph and state."""

    async def generate_plan(
        self,
        student_id: str,
        days: int = 7,
        sessions_per_day: int = 2,
        minutes_per_session: int = 30,
    ) -> Dict[str, Any]:
        """Generate a multi-day study plan.

        Args:
            student_id: Student identifier.
            days: Number of days to plan.
            sessions_per_day: Study sessions per day.
            minutes_per_session: Minutes per session.

        Returns:
            Structured study plan with daily goals.
        """
        # Get review queue
        scheduler = SpacedRepetitionScheduler()
        review_queue = await scheduler.get_review_queue(student_id, limit=20)

        # Get knowledge graph recommendations
        weak_topics = [q["topic"] for q in review_queue[:5]]
        kg_paths: List[str] = []
        for topic in weak_topics:
            node = knowledge_graph.find_node(topic)
            if node:
                prereqs = knowledge_graph.get_all_prerequisites(node.id)
                for p in prereqs:
                    if p.name not in kg_paths:
                        kg_paths.append(p.name)

        # Deduplicate and order
        all_topics: List[str] = []
        seen: set = set()
        for t in kg_paths + weak_topics:
            if t not in seen:
                seen.add(t)
                all_topics.append(t)

        if not all_topics:
            return {"student_id": student_id, "days": [], "message": "No weak areas detected"}

        # Distribute across days
        daily_plan = []
        topics_per_day = max(1, len(all_topics) // days + 1)

        for day in range(days):
            start = day * topics_per_day
            end = start + topics_per_day
            day_topics = all_topics[start:end]

            if not day_topics:
                continue

            sessions = []
            for i in range(sessions_per_day):
                session_topics = day_topics[i::sessions_per_day]
                if session_topics:
                    sessions.append({
                        "session": i + 1,
                        "duration_minutes": minutes_per_session,
                        "topics": session_topics,
                        "focus": self._session_focus(session_topics),
                    })

            daily_plan.append({
                "day": day + 1,
                "total_topics": len(day_topics),
                "total_minutes": len(sessions) * minutes_per_session,
                "sessions": sessions,
            })

        now = datetime.now(timezone.utc)
        return {
            "student_id": student_id,
            "generated_at": now.isoformat(),
            "plan_days": days,
            "total_study_minutes": sum(d["total_minutes"] for d in daily_plan),
            "days": daily_plan,
            "weak_topics_identified": weak_topics,
            "prerequisite_gaps": kg_paths,
        }

    async def get_next_session(
        self,
        student_id: str,
    ) -> Dict[str, Any]:
        """Get the next recommended study session."""
        plan = await self.generate_plan(student_id, days=1, sessions_per_day=1)
        if not plan.get("days"):
            return {"topics": [], "duration_minutes": 0, "message": "No study needed"}
        return plan["days"][0]["sessions"][0]

    def _session_focus(self, topics: List[str]) -> str:
        if len(topics) <= 1:
            return "deep_dive"
        return "varied_practice"


# ── Adaptive Tutor Integration ─────────────────────────────────────


class AdaptiveTutor:
    """Wraps the tutor agent with adaptive difficulty and knowledge state."""

    async def get_recommended_difficulty(
        self,
        student_id: str,
        topic: str,
    ) -> str:
        """Determine appropriate difficulty based on mastery."""
        state = await knowledge_state.get_state(student_id, topic)
        mastery = state.get("mastery", 0.0)

        if mastery < 0.4:
            return "beginner"
        elif mastery < 0.7:
            return "intermediate"
        else:
            return "advanced"

    async def get_practice_suggestions(
        self,
        student_id: str,
        topic: str,
        count: int = 5,
    ) -> List[Dict[str, Any]]:
        """Get practice problems at the right difficulty level."""
        difficulty = await self.get_recommended_difficulty(student_id, topic)
        state = await knowledge_state.get_state(student_id, topic)
        mastery = state.get("mastery", 0.0)

        results = await hybrid_search.search(
            query=topic,
            collections=["questions"],
            limit_per_collection=count * 2,
            filters={"difficulty": difficulty} if mastery < 0.7 else None,
            use_mmr=True,
        )

        suggestions = []
        for r in results[:count]:
            suggestions.append({
                "id": r.id,
                "title": r.payload.get("title", ""),
                "difficulty": r.payload.get("difficulty", difficulty),
                "tags": r.payload.get("tags", []),
                "relevance_score": r.score,
                "recommended_difficulty": difficulty,
                "current_mastery": mastery,
            })

        return suggestions


# ── Singletons ─────────────────────────────────────────────────────

knowledge_state = KnowledgeState()
spaced_repetition = SpacedRepetitionScheduler()
adaptive_planner = AdaptiveStudyPlanner()
adaptive_tutor = AdaptiveTutor()

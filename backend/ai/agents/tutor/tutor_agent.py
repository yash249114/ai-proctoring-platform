"""AI Tutor Agent — personalized teaching assistant.

Uses RAG to retrieve knowledge, generates explanations tailored
to student skill level, provides hints without revealing solutions.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from ai.core.types import TaskType, StudentProfile
from ai.core.prompts import PromptLibrary
from ai.llm.router import llm_router
from ai.rag.pipeline import rag_pipeline
from ai.rag.qdrant_store import qdrant_store
from ai.observability.metrics import metrics

logger = logging.getLogger(__name__)


class TutorAgent:
    """AI tutoring agent with RAG-enhanced explanations.

    Capabilities:
    - Explain concepts at student's skill level
    - Provide progressive hints for stuck students
    - Generate practice problems
    - Track learning progress
    """

    async def explain(
        self,
        topic: str,
        question: str,
        student_id: Optional[str] = None,
        skill_level: str = "intermediate",
    ) -> Dict[str, Any]:
        """Generate a personalized explanation.

        Args:
            topic: The topic to explain.
            question: Student's specific question.
            student_id: Optional student ID for personalization.
            skill_level: Student's skill level.

        Returns:
            Dict with explanation, examples, practice suggestions.
        """
        # Retrieve student profile for personalization
        weak_areas = []
        recent_performance = "N/A"
        if student_id:
            profile = await self._get_student_context(student_id)
            weak_areas = profile.get("weaknesses", [])
            recent_performance = profile.get("recent_performance", "N/A")

        # Retrieve knowledge via RAG
        rag_ctx = await rag_pipeline.retrieve_for_tutoring(
            topic=topic,
            student_id=student_id,
            skill_level=skill_level,
        )

        # Generate explanation
        result = await llm_router.complete_with_prompt(
            task=TaskType.TUTORING,
            prompt_name="tutor_explanation",
            topic=topic,
            question=question,
            skill_level=skill_level,
            weak_areas=", ".join(weak_areas) if weak_areas else "none identified",
            recent_performance=recent_performance,
            knowledge_context=rag_ctx.to_prompt_context(),
        )

        metrics.increment("tutor.explain")
        return result

    async def hint(
        self,
        problem_title: str,
        problem_description: str,
        constraints: str,
        language: str,
        current_code: str,
        attempt_history: str = "",
    ) -> Dict[str, Any]:
        """Provide a progressive hint without revealing the solution.

        Args:
            problem_title: Title of the problem.
            problem_description: Problem description.
            constraints: Problem constraints.
            language: Programming language.
            current_code: Student's current code.
            attempt_history: Number of previous attempts.

        Returns:
            Dict with hint, hint_level, concept_to_review.
        """
        result = await llm_router.complete_with_prompt(
            task=TaskType.TUTORING,
            prompt_name="tutor_hint",
            problem_title=problem_title,
            problem_description=problem_description,
            constraints=constraints,
            language=language,
            current_code=current_code,
            attempt_history=attempt_history,
        )

        metrics.increment("tutor.hint")
        return result

    async def suggest_practice(
        self,
        student_id: str,
        topic: str,
        count: int = 3,
    ) -> List[Dict[str, Any]]:
        """Suggest practice problems based on student weaknesses.

        Args:
            student_id: Student ID.
            topic: Topic to practice.
            count: Number of suggestions.

        Returns:
            List of suggested problems with difficulty.
        """
        # Find problems matching student's weak areas
        results = await rag_pipeline.semantic_search(
            query=topic,
            collections=["questions"],
            limit=count,
        )

        suggestions = []
        for r in results:
            suggestions.append({
                "id": r.id,
                "title": r.payload.get("title", ""),
                "difficulty": r.payload.get("difficulty", "medium"),
                "tags": r.payload.get("tags", []),
                "relevance_score": r.score,
            })

        metrics.increment("tutor.suggest_practice")
        return suggestions

    async def _get_student_context(self, student_id: str) -> Dict[str, Any]:
        """Retrieve student profile and recent performance."""
        results = await qdrant_store.retrieve("student_profiles", [student_id])
        if results:
            return results[0].get("payload", {})
        return {}


# Singleton
tutor_agent = TutorAgent()

"""AI Question Generator — create assessment questions from specifications.

Generates coding and MCQ questions with test cases,
calibrated difficulty, and rubrics.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from ai.core.types import TaskType
from ai.core.prompts import PromptLibrary
from ai.llm.router import llm_router
from ai.rag.pipeline import rag_pipeline
from ai.rag.qdrant_store import qdrant_store
from ai.services.ingestion import ingestion_pipeline
from ai.observability.metrics import metrics

logger = logging.getLogger(__name__)


class QuestionGenerator:
    """AI question generator for assessments.

    Capabilities:
    - Generate coding questions with test cases
    - Generate MCQ questions with distractors
    - Calibrate difficulty based on topic and level
    - Avoid duplicate questions via semantic search
    """

    async def generate_coding_question(
        self,
        topic: str,
        difficulty: str = "medium",
        question_type: str = "coding",
        tags: Optional[List[str]] = None,
        company_context: str = "",
        avoid_duplicates: bool = True,
    ) -> Dict[str, Any]:
        """Generate a coding question.

        Args:
            topic: Programming topic (e.g., "arrays", "trees", "dp").
            difficulty: easy / medium / hard.
            question_type: Type of coding question.
            tags: Tags for categorization.
            company_context: Company-specific context.
            avoid_duplicates: Whether to check for duplicates.

        Returns:
            Dict with question, test cases, hints.
        """
        existing_titles = []
        if avoid_duplicates:
            existing_titles = await self._find_existing_titles(topic, limit=10)

        result = await llm_router.complete_with_prompt(
            task=TaskType.QUESTION_GEN,
            prompt_name="generate_coding_question",
            topic=topic,
            difficulty=difficulty,
            question_type=question_type,
            tags=", ".join(tags or []),
            company_context=company_context or "general",
            existing_question_titles=", ".join(existing_titles) if existing_titles else "none",
        )

        # Check semantic similarity with existing questions
        if avoid_duplicates and "title" in result:
            is_unique = await self._check_uniqueness(result["title"], result.get("description", ""))
            result["is_unique"] = is_unique
            if not is_unique:
                result["warning"] = "Question may be too similar to existing questions"

        metrics.increment("question_generator.generate_coding")
        return result

    async def generate_mcq_question(
        self,
        topic: str,
        difficulty: str = "medium",
        num_options: int = 4,
    ) -> Dict[str, Any]:
        """Generate a multiple-choice question.

        Args:
            topic: Topic for the question.
            difficulty: easy / medium / hard.
            num_options: Number of answer options.

        Returns:
            Dict with question, options, correct answer, explanation.
        """
        result = await llm_router.complete_with_prompt(
            task=TaskType.QUESTION_GEN,
            prompt_name="generate_mcq_question",
            topic=topic,
            difficulty=difficulty,
            num_options=str(num_options),
        )

        metrics.increment("question_generator.generate_mcq")
        return result

    async def generate_batch(
        self,
        topics: List[str],
        difficulty: str = "medium",
        questions_per_topic: int = 2,
        company_context: str = "",
    ) -> List[Dict[str, Any]]:
        """Generate multiple questions across topics.

        Args:
            topics: List of topics.
            difficulty: Difficulty level.
            questions_per_topic: Questions to generate per topic.
            company_context: Company-specific context.

        Returns:
            List of generated questions.
        """
        questions = []
        for topic in topics:
            for _ in range(questions_per_topic):
                q = await self.generate_coding_question(
                    topic=topic,
                    difficulty=difficulty,
                    company_context=company_context,
                )
                if "error" not in q:
                    questions.append(q)

        metrics.increment("question_generator.generate_batch")
        return questions

    async def generate_with_rubric(
        self,
        topic: str,
        difficulty: str = "medium",
        custom_rubric: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Generate a question with an associated grading rubric.

        Args:
            topic: Programming topic.
            difficulty: Difficulty level.
            custom_rubric: Custom rubric criteria.

        Returns:
            Dict with question and rubric.
        """
        question = await self.generate_coding_question(
            topic=topic,
            difficulty=difficulty,
        )

        if "error" in question:
            return question

        # Generate rubric
        rubric_prompt = f"""Generate a grading rubric for this coding question:

Title: {question.get('title', '')}
Description: {question.get('description', '')}
Difficulty: {difficulty}

Return JSON with:
{{
  "name": "<rubric name>",
  "criteria": [
    {{"name": "<criterion>", "description": "<what to evaluate>", "max_points": 100, "weight": <0-1>}}
  ],
  "weights": {{"<criterion>": <weight>, ...}}
}}"""

        rubric_result = await llm_router.complete_json(
            task=TaskType.GRADING,
            messages=[{"role": "user", "content": rubric_prompt}],
            temperature=0.1,
            max_tokens=500,
        )

        question["rubric"] = rubric_result
        return question

    async def _find_existing_titles(self, topic: str, limit: int = 10) -> List[str]:
        """Find existing question titles for deduplication."""
        results = await rag_pipeline.semantic_search(
            query=topic,
            collections=["questions"],
            limit=limit,
        )
        return [r.payload.get("title", "") for r in results]

    async def _check_uniqueness(self, title: str, description: str) -> bool:
        """Check if a question is sufficiently unique."""
        text = f"{title}: {description}"
        results = await rag_pipeline.semantic_search(
            query=text,
            collections=["questions"],
            limit=3,
        )

        # If any result has score > 0.85, it's too similar
        for r in results:
            if r.score > 0.85:
                return False
        return True


# Singleton
question_generator = QuestionGenerator()

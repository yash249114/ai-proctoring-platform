"""Explainable grading system — transparent, evidence-based evaluation.

Every grade comes with:
- Rubric-based scoring
- Evidence citations from the code
- Confidence scores
- Detailed reasoning chain
"""

from __future__ import annotations

import json
import logging
import time
from typing import Any, Dict, List, Optional

from ai.core.types import (
    EvaluationResult,
    GradingRubric,
    RubricCriterion,
    TaskType,
)
from ai.core.utils import parse_json_response
from ai.llm.router import llm_router
from ai.rag.pipeline import rag_pipeline
from ai.observability.tracing import tracing

logger = logging.getLogger(__name__)


# ── Default Rubrics ─────────────────────────────────────────────────

DEFAULT_CODING_RUBRIC = GradingRubric(
    name="coding_evaluation",
    criteria=[
        RubricCriterion(
            name="correctness",
            description="Does the code solve the problem correctly?",
            max_points=100,
            weight=0.35,
        ),
        RubricCriterion(
            name="efficiency",
            description="Is the time and space complexity optimal?",
            max_points=100,
            weight=0.25,
        ),
        RubricCriterion(
            name="code_quality",
            description="Is the code readable, well-structured, and maintainable?",
            max_points=100,
            weight=0.20,
        ),
        RubricCriterion(
            name="edge_cases",
            description="Does the code handle edge cases and boundary conditions?",
            max_points=100,
            weight=0.10,
        ),
        RubricCriterion(
            name="algorithm",
            description="Is the algorithmic approach sound and appropriate?",
            max_points=100,
            weight=0.10,
        ),
    ],
    weights={
        "correctness": 0.35,
        "efficiency": 0.25,
        "code_quality": 0.20,
        "edge_cases": 0.10,
        "algorithm": 0.10,
    },
)


class ExplainableGrader:
    """Grade submissions with full explainability.

    Each grading produces:
    1. Per-criterion scores with evidence
    2. Overall score (weighted)
    3. Confidence estimate
    4. Detailed reasoning chain
    5. RAG-sourced comparison to reference solutions
    """

    def __init__(self, rubric: Optional[GradingRubric] = None):
        self.rubric = rubric or DEFAULT_CODING_RUBRIC

    async def grade_coding(
        self,
        question: Dict[str, Any],
        code: str,
        language: str = "python",
        student_id: Optional[str] = None,
    ) -> EvaluationResult:
        """Grade a coding submission with full explainability.

        Pipeline:
        1. Retrieve RAG context (similar questions, solutions, student history)
        2. LLM evaluation with rubric criteria
        3. Score aggregation with confidence calculation
        4. Evidence compilation
        """
        start_time = time.perf_counter()

        # Step 1: RAG context
        rag_ctx = await rag_pipeline.retrieve_for_evaluation(
            question=question,
            student_answer=code,
            student_id=student_id,
        )
        rag_context_str = rag_ctx.to_prompt_context()

        # Step 2: Rubric context
        rubric_str = self._format_rubric()

        # Step 3: LLM evaluation
        from ai.core.prompts import PromptLibrary

        rendered = PromptLibrary.render(
            "code_evaluation",
            title=question.get("title", ""),
            description=question.get("description", ""),
            constraints=question.get("constraints", "None"),
            sample_input=question.get("sample_input", "None"),
            sample_output=question.get("sample_output", "None"),
            language=language,
            code=code,
            rag_context=f"{rag_context_str}\n\nRUBRIC:\n{rubric_str}",
        )

        llm_result = await llm_router.complete_json(
            task=TaskType.EVALUATION,
            messages=[{"role": "user", "content": rendered}],
            temperature=0.1,
            max_tokens=1500,
        )

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        # Step 4: Parse and structure result
        if "error" in llm_result:
            return EvaluationResult(
                score=0,
                verdict="evaluation_error",
                reasoning=llm_result["error"],
                model_used=llm_result.get("_meta", {}).get("model", "unknown"),
                latency_ms=elapsed_ms,
            )

        return self._build_result(llm_result, elapsed_ms, rag_ctx)

    async def grade_with_custom_rubric(
        self,
        question: Dict[str, Any],
        code: str,
        rubric: GradingRubric,
        language: str = "python",
        student_id: Optional[str] = None,
    ) -> EvaluationResult:
        """Grade with a custom rubric instead of the default."""
        original_rubric = self.rubric
        self.rubric = rubric
        try:
            return await self.grade_coding(question, code, language, student_id)
        finally:
            self.rubric = original_rubric

    def _build_result(
        self,
        llm_output: Dict[str, Any],
        elapsed_ms: float,
        rag_ctx,
    ) -> EvaluationResult:
        """Transform LLM output into a structured EvaluationResult.

        Confidence is calculated using a multi-factor model:
        1. LLM self-reported confidence (if present)
        2. Data availability (complexity, evidence, rubric scores)
        3. RAG context quality (density and relevance of retrieved docs)
        4. Rubric score variance (high variance = less confident)
        """
        rubric_scores = llm_output.get("rubric_scores", {})

        # Calculate weighted score if rubric_scores present
        if rubric_scores:
            weighted = 0.0
            for criterion in self.rubric.criteria:
                score = rubric_scores.get(criterion.name, 50.0)
                weighted += score * criterion.weight
            final_score = weighted
        else:
            final_score = llm_output.get("score", 0.0)

        # ── Confidence calculation ─────────────────────────────────
        # Factor 1: LLM self-reported confidence (0-0.2)
        llm_confidence = llm_output.get("confidence")
        c1 = max(0.0, min(0.2, (llm_confidence or 0.5) * 0.2))

        # Factor 2: Data availability (0-0.35)
        c2 = 0.0
        if llm_output.get("time_complexity") not in (None, "unknown"):
            c2 += 0.08
        if llm_output.get("space_complexity") not in (None, "unknown"):
            c2 += 0.07
        if llm_output.get("evidence") and len(llm_output.get("evidence", [])) >= 2:
            c2 += 0.1
        elif llm_output.get("evidence"):
            c2 += 0.05
        if llm_output.get("reasoning") and len(llm_output.get("reasoning", "")) > 50:
            c2 += 0.05
        if llm_output.get("strengths") and llm_output.get("improvements"):
            c2 += 0.05

        # Factor 3: RAG context quality (0-0.25)
        c3 = 0.0
        if rag_ctx.reference_solutions:
            avg_score = sum(r.score for r in rag_ctx.reference_solutions) / len(rag_ctx.reference_solutions)
            c3 += 0.1 * avg_score
        if rag_ctx.similar_questions:
            avg_sim = sum(r.score for r in rag_ctx.similar_questions) / len(rag_ctx.similar_questions)
            c3 += 0.08 * avg_sim
        if rag_ctx.knowledge_articles:
            c3 += 0.04
        if rag_ctx.student_history:
            c3 += 0.03

        # Factor 4: Rubric score consistency (0-0.2)
        c4 = 0.0
        if rubric_scores and len(rubric_scores) >= 3:
            scores = list(rubric_scores.values())
            mean = sum(scores) / len(scores)
            variance = sum((s - mean) ** 2 for s in scores) / len(scores)
            std_dev = variance ** 0.5
            c4 = max(0.0, 0.2 * (1.0 - std_dev / 100.0))

        confidence = min(c1 + c2 + c3 + c4, 1.0)

        return EvaluationResult(
            score=round(final_score, 2),
            verdict=llm_output.get("verdict", "unknown"),
            reasoning=llm_output.get("reasoning", ""),
            time_complexity=llm_output.get("time_complexity", "unknown"),
            space_complexity=llm_output.get("space_complexity", "unknown"),
            strengths=llm_output.get("strengths", []),
            improvements=llm_output.get("improvements", []),
            evidence=llm_output.get("evidence", []),
            confidence=round(confidence, 2),
            rubric_scores=rubric_scores,
            model_used=llm_output.get("_meta", {}).get("model", ""),
            latency_ms=elapsed_ms,
        )

    def _format_rubric(self) -> str:
        """Format rubric for prompt injection."""
        lines = ["EVALUATION RUBRIC:"]
        for c in self.rubric.criteria:
            lines.append(
                f"  - {c.name} (weight: {self.rubric.weights.get(c.name, 0):.0%}): "
                f"{c.description} [0-{c.max_points}]"
            )
        return "\n".join(lines)


# Singleton
explainable_grader = ExplainableGrader()

"""AI quality benchmarks — grading accuracy, hallucination detection, response consistency.

Provides:
1. GradingQualityEvaluator — compare AI grades vs human-graded ground truth
2. HallucinationDetector — measure factual accuracy and contradictions
3. ResponseConsistencyEvaluator — measure consistency across repeated calls
"""

from __future__ import annotations

import json
import logging
import statistics
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger(__name__)


# ── Grading Quality ──────────────────────────────────────────────

@dataclass
class GradingSample:
    question: Dict[str, Any]
    code: str
    human_score: float
    human_verdict: str
    student_id: Optional[str] = None


@dataclass
class GradingQualityMetrics:
    """Statistics comparing AI grades against human labels."""
    samples: int = 0
    mean_absolute_error: float = 0.0
    root_mean_squared_error: float = 0.0
    accuracy: float = 0.0
    precision: float = 0.0
    recall: float = 0.0
    f1_score: float = 0.0
    agreement_rate: float = 0.0
    avg_confidence: float = 0.0
    score_correlation: float = 0.0


class GradingQualityEvaluator:
    """Evaluate grading accuracy by comparing AI vs human grades."""

    def __init__(self, grader_fn: Callable):
        self.grader_fn = grader_fn

    async def evaluate(
        self,
        samples: List[GradingSample],
    ) -> GradingQualityMetrics:
        from ai.evaluation.grading import EvaluationResult

        total_error = 0.0
        squared_errors: List[float] = []
        ai_scores: List[float] = []
        human_scores: List[float] = []
        confidences: List[float] = []
        correct_verdicts = 0
        true_positives = 0
        false_positives = 0
        true_negatives = 0
        false_negatives = 0

        for sample in samples:
            try:
                result: EvaluationResult = await self.grader_fn(
                    question=sample.question,
                    code=sample.code,
                    student_id=sample.student_id,
                )

                error = abs(result.score - sample.human_score)
                total_error += error
                squared_errors.append(error ** 2)
                ai_scores.append(result.score)
                human_scores.append(sample.human_score)
                confidences.append(result.confidence)

                if result.verdict == sample.human_verdict:
                    correct_verdicts += 1

                if sample.human_verdict == "correct":
                    if result.verdict == "correct":
                        true_positives += 1
                    else:
                        false_negatives += 1
                else:
                    if result.verdict == "correct":
                        false_positives += 1
                    else:
                        true_negatives += 1

            except Exception as e:
                logger.error("Evaluation failed for sample: %s", e)

        n = len(samples)
        metrics = GradingQualityMetrics(samples=n)

        if n == 0:
            return metrics

        metrics.mean_absolute_error = total_error / n
        metrics.root_mean_squared_error = (
            statistics.mean(squared_errors) ** 0.5 if squared_errors else 0.0
        )

        metrics.agreement_rate = correct_verdicts / n
        metrics.avg_confidence = (
            statistics.mean(confidences) if confidences else 0.0
        )

        denom_p = true_positives + false_positives
        denom_r = true_positives + false_negatives
        metrics.precision = (
            true_positives / denom_p if denom_p > 0 else 0.0
        )
        metrics.recall = (
            true_positives / denom_r if denom_r > 0 else 0.0
        )
        denom_f1 = metrics.precision + metrics.recall
        metrics.f1_score = (
            2 * metrics.precision * metrics.recall / denom_f1
            if denom_f1 > 0 else 0.0
        )

        if len(ai_scores) > 1:
            try:
                metrics.score_correlation = statistics.correlation(
                    ai_scores, human_scores
                )
            except statistics.StatisticsError:
                metrics.score_correlation = 0.0

        return metrics

    @staticmethod
    def print_report(metrics: GradingQualityMetrics) -> str:
        return f"""
=== GRADING QUALITY REPORT ===
Samples evaluated     : {metrics.samples}
Mean Absolute Error   : {metrics.mean_absolute_error:.2f}
RMSE                  : {metrics.root_mean_squared_error:.2f}
Verdict Agreement     : {metrics.agreement_rate:.2%}
Precision             : {metrics.precision:.4f}
Recall                : {metrics.recall:.4f}
F1 Score              : {metrics.f1_score:.4f}
Score Correlation     : {metrics.score_correlation:.4f}
Avg Confidence        : {metrics.avg_confidence:.2%}
"""


# ── Hallucination Detection ──────────────────────────────────────

@dataclass
class HallucinationSample:
    prompt: str
    response: str
    known_facts: Dict[str, Any]


@dataclass
class HallucinationMetrics:
    total_samples: int = 0
    factual_errors: int = 0
    contradiction_rate: float = 0.0
    unsubstantiated_claims: int = 0
    hallucination_rate: float = 0.0
    avg_factual_accuracy: float = 0.0
    error_types: Dict[str, int] = field(default_factory=dict)


class HallucinationDetector:
    """Measure hallucination rate in LLM responses.

    Uses consistency checks and known-fact verification.
    """

    def __init__(self, llm_router=None):
        from ai.llm.router import llm_router as default_router
        self.llm_router = llm_router or default_router

    async def evaluate_response(
        self,
        prompt: str,
        response: str,
        known_facts: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Analyze a single response for potential hallucinations."""
        from ai.core.types import TaskType

        check_prompt = f"""Analyze this AI response for factual accuracy and hallucinations.

PROMPT: {prompt[:1000]}

RESPONSE: {response[:2000]}

{"KNOWN FACTS: " + json.dumps(known_facts) if known_facts else ""}

Check for:
1. Contradictions of established facts
2. Made-up statistics, numbers, or citations
3. Claims not supported by the provided context
4. Logical inconsistencies
5. Overconfidence in uncertain statements

Return JSON:
{{
  "has_hallucination": true|false,
  "hallucination_type": "contradiction"|"fabrication"|"unsupported_claim"|"inconsistency"|"none",
  "hallucinated_statements": ["<exact quote of problematic statement>", ...],
  "severity": "high"|"medium"|"low"|"none",
  "explanation": "<why this is or isn't a hallucination>",
  "factual_accuracy_score": <0.0-1.0>,
  "confidence": <0.0-1.0>
}}"""

        result = await self.llm_router.complete_json(
            task=None,
            messages=[{"role": "user", "content": check_prompt}],
            temperature=0.0,
            max_tokens=500,
        )

        return result if "error" not in result else {
            "has_hallucination": False,
            "hallucination_type": "none",
            "hallucinated_statements": [],
            "severity": "none",
            "explanation": "Evaluation failed",
            "factual_accuracy_score": 1.0,
            "confidence": 0.0,
        }

    async def evaluate_batch(
        self,
        samples: List[HallucinationSample],
    ) -> HallucinationMetrics:
        metrics = HallucinationMetrics(total_samples=len(samples))
        accuracy_scores: List[float] = []

        for sample in samples:
            result = await self.evaluate_response(
                prompt=sample.prompt,
                response=sample.response,
                known_facts=sample.known_facts,
            )

            if result.get("has_hallucination"):
                metrics.hallucination_rate += 1
                htype = result.get("hallucination_type", "unknown")
                metrics.error_types[htype] = metrics.error_types.get(htype, 0) + 1
                if result.get("hallucinated_statements"):
                    metrics.unsubstantiated_claims += len(
                        result.get("hallucinated_statements", [])
                    )

            accuracy = result.get("factual_accuracy_score", 1.0)
            accuracy_scores.append(accuracy)

        n = metrics.total_samples
        if n > 0:
            metrics.hallucination_rate = metrics.hallucination_rate / n
            metrics.avg_factual_accuracy = sum(accuracy_scores) / n
            metrics.contradiction_rate = (
                metrics.error_types.get("contradiction", 0) / n
            )

        return metrics

    @staticmethod
    def print_report(metrics: HallucinationMetrics) -> str:
        error_breakdown = "\n".join(
            f"  {k}: {v}" for k, v in metrics.error_types.items()
        ) if metrics.error_types else "  None detected"

        return f"""
=== HALLUCINATION REPORT ===
Total Samples         : {metrics.total_samples}
Hallucination Rate    : {metrics.hallucination_rate:.2%}
Contradiction Rate    : {metrics.contradiction_rate:.2%}
Avg Factual Accuracy  : {metrics.avg_factual_accuracy:.2%}
Unsubstantiated Claims: {metrics.unsubstantiated_claims}

Error Type Breakdown:
{error_breakdown}
"""


# ── Response Consistency ─────────────────────────────────────────

@dataclass
class ConsistencyMetrics:
    num_calls: int = 0
    score_std_dev: float = 0.0
    verdict_consistency: float = 0.0
    semantic_similarity: float = 0.0
    is_consistent: bool = True


class ResponseConsistencyEvaluator:
    """Measure how consistent AI responses are across repeated calls."""

    def __init__(self, callable_fn: Callable):
        self.callable_fn = callable_fn

    async def evaluate(
        self,
        question: Dict[str, Any],
        code: str,
        num_calls: int = 5,
    ) -> ConsistencyMetrics:
        from ai.evaluation.grading import EvaluationResult

        scores: List[float] = []
        verdicts: List[str] = []

        for _ in range(num_calls):
            result: EvaluationResult = await self.callable_fn(
                question=question,
                code=code,
            )
            scores.append(result.score)
            verdicts.append(result.verdict)

        metrics = ConsistencyMetrics(num_calls=num_calls)

        if len(scores) > 1:
            metrics.score_std_dev = statistics.stdev(scores)

        mode_verdict = max(set(verdicts), key=verdicts.count)
        metrics.verdict_consistency = verdicts.count(mode_verdict) / len(verdicts)

        metrics.is_consistent = (
            metrics.score_std_dev < 10.0
            and metrics.verdict_consistency > 0.6
        )

        return metrics

    @staticmethod
    def print_report(metrics: ConsistencyMetrics) -> str:
        status = "CONSISTENT" if metrics.is_consistent else "INCONSISTENT"
        return f"""
=== RESPONSE CONSISTENCY REPORT ===
Calls Made            : {metrics.num_calls}
Score Std Dev         : {metrics.score_std_dev:.2f}
Verdict Consistency   : {metrics.verdict_consistency:.2%}
Semantic Similarity   : {metrics.semantic_similarity:.4f}
Overall Status        : {status}
"""

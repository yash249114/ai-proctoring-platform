"""Shared types for the AI module."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional


class TaskType(str, Enum):
    """Task types for LLM routing."""
    EVALUATION = "evaluation"
    CODE_ANALYSIS = "code_analysis"
    FEEDBACK = "feedback"
    GRADING = "grading"
    TUTORING = "tutoring"
    INTERVIEW = "interview"
    QUESTION_GEN = "question_generation"
    SIMPLIFICATION = "simplification"
    PROCTORING = "proctoring"
    SEARCH = "search"


class ModelTier(str, Enum):
    """Model tiers for cost/performance tradeoffs."""
    FAST = "fast"
    BALANCED = "balanced"
    PREMIUM = "premium"
    CODE = "code"


@dataclass
class EvaluationResult:
    """Structured result from code evaluation."""
    score: float = 0.0
    verdict: str = "unknown"
    reasoning: str = ""
    time_complexity: str = "unknown"
    space_complexity: str = "unknown"
    strengths: List[str] = field(default_factory=list)
    improvements: List[str] = field(default_factory=list)
    evidence: List[str] = field(default_factory=list)
    confidence: float = 0.0
    rubric_scores: Dict[str, float] = field(default_factory=dict)
    model_used: str = ""
    latency_ms: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "score": self.score,
            "verdict": self.verdict,
            "reasoning": self.reasoning,
            "time_complexity": self.time_complexity,
            "space_complexity": self.space_complexity,
            "strengths": self.strengths,
            "improvements": self.improvements,
            "evidence": self.evidence,
            "confidence": self.confidence,
            "rubric_scores": self.rubric_scores,
            "model_used": self.model_used,
            "latency_ms": self.latency_ms,
        }


@dataclass
class GradingRubric:
    """Rubric for consistent grading."""
    name: str
    criteria: List[RubricCriterion] = field(default_factory=list)
    weights: Dict[str, float] = field(default_factory=dict)


@dataclass
class RubricCriterion:
    """Single rubric criterion."""
    name: str
    description: str
    max_points: float = 100.0
    weight: float = 1.0


@dataclass
class ProctoringEvent:
    """Proctoring event for analysis."""
    event_type: str
    timestamp: str = ""
    severity: str = "low"
    duration_seconds: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StudentProfile:
    """Student profile for personalization."""
    student_id: str
    name: str = ""
    strengths: List[str] = field(default_factory=list)
    weaknesses: List[str] = field(default_factory=list)
    topics_mastered: List[str] = field(default_factory=list)
    topics_to_improve: List[str] = field(default_factory=list)
    learning_style: str = ""
    average_score: float = 0.0
    total_assessments: int = 0
    performance_history: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class SearchResult:
    """Search result from vector store."""
    id: str
    score: float
    payload: Dict[str, Any] = field(default_factory=dict)
    collection: str = ""


@dataclass
class RAGContext:
    """Context assembled for RAG-enhanced generation."""
    question_context: str = ""
    similar_questions: List[SearchResult] = field(default_factory=list)
    reference_solutions: List[SearchResult] = field(default_factory=list)
    knowledge_articles: List[SearchResult] = field(default_factory=list)
    student_history: List[SearchResult] = field(default_factory=list)
    rubric_context: str = ""

    def to_prompt_context(self) -> str:
        """Convert to string for prompt injection."""
        parts = []
        if self.question_context:
            parts.append(f"CONTEXT:\n{self.question_context}")
        if self.similar_questions:
            items = "\n".join(
                f"  {i}. [{r.score:.2f}] {r.payload.get('title', 'N/A')}"
                for i, r in enumerate(self.similar_questions, 1)
            )
            parts.append(f"SIMILAR QUESTIONS:\n{items}")
        if self.reference_solutions:
            items = "\n".join(
                f"  {i}. [{r.score:.2f}] {r.payload.get('approach', 'N/A')}"
                for i, r in enumerate(self.reference_solutions, 1)
            )
            parts.append(f"REFERENCE SOLUTIONS:\n{items}")
        if self.knowledge_articles:
            items = "\n".join(
                f"  {i}. {r.payload.get('title', 'N/A')}"
                for i, r in enumerate(self.knowledge_articles, 1)
            )
            parts.append(f"KNOWLEDGE BASE:\n{items}")
        if self.rubric_context:
            parts.append(f"RUBRIC:\n{self.rubric_context}")
        return "\n\n".join(parts)


@dataclass
class PromptTemplate:
    """Named prompt template."""
    name: str
    template: str
    input_variables: List[str] = field(default_factory=list)
    model_tier: ModelTier = ModelTier.BALANCED
    temperature: float = 0.1
    max_tokens: int = 1000


@dataclass
class WorkflowState:
    """Generic workflow state for LangGraph."""
    pipeline: str = ""
    stage: str = ""
    input_data: Dict[str, Any] = field(default_factory=dict)
    output_data: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

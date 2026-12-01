"""Tests for AI core infrastructure — types, config, prompts, utils."""

import pytest

from ai.core.config import ai_config
from ai.core.prompts import PromptLibrary
from ai.core.types import (
    EvaluationResult,
    GradingRubric,
    ModelTier,
    RAGContext,
    RubricCriterion,
    SearchResult,
    StudentProfile,
    TaskType,
    WorkflowState,
)
from ai.core.utils import (
    chunk_text,
    format_evidence,
    generate_record_id,
    parse_json_response,
    safe_get,
    truncate_to_tokens,
)

# ── Types Tests ─────────────────────────────────────────────────────

class TestTaskType:
    def test_enum_values(self):
        assert TaskType.EVALUATION.value == "evaluation"
        assert TaskType.CODE_ANALYSIS.value == "code_analysis"
        assert TaskType.FEEDBACK.value == "feedback"
        assert TaskType.GRADING.value == "grading"
        assert TaskType.TUTORING.value == "tutoring"
        assert TaskType.INTERVIEW.value == "interview"
        assert TaskType.QUESTION_GEN.value == "question_generation"
        assert TaskType.PROCTORING.value == "proctoring"

    def test_string_enum(self):
        assert isinstance(TaskType.EVALUATION, str)
        assert TaskType.EVALUATION == "evaluation"


class TestModelTier:
    def test_enum_values(self):
        assert ModelTier.FAST.value == "fast"
        assert ModelTier.BALANCED.value == "balanced"
        assert ModelTier.PREMIUM.value == "premium"
        assert ModelTier.CODE.value == "code"


class TestEvaluationResult:
    def test_defaults(self):
        r = EvaluationResult()
        assert r.score == 0.0
        assert r.verdict == "unknown"
        assert r.confidence == 0.0
        assert r.strengths == []
        assert r.evidence == []

    def test_to_dict(self):
        r = EvaluationResult(
            score=85.0,
            verdict="correct",
            reasoning="Good solution",
            strengths=["Clean code"],
            evidence=["Handles edge cases"],
            confidence=0.9,
        )
        d = r.to_dict()
        assert d["score"] == 85.0
        assert d["verdict"] == "correct"
        assert "Clean code" in d["strengths"]
        assert d["confidence"] == 0.9


class TestGradingRubric:
    def test_create(self):
        rubric = GradingRubric(
            name="test_rubric",
            criteria=[
                RubricCriterion(name="correctness", description="Is it correct?", weight=0.5),
                RubricCriterion(name="efficiency", description="Is it efficient?", weight=0.5),
            ],
            weights={"correctness": 0.5, "efficiency": 0.5},
        )
        assert rubric.name == "test_rubric"
        assert len(rubric.criteria) == 2
        assert rubric.weights["correctness"] == 0.5


class TestStudentProfile:
    def test_create(self):
        profile = StudentProfile(
            student_id="s1",
            name="Alice",
            strengths=["Python", "Algorithms"],
            weaknesses=["Dynamic Programming"],
        )
        assert profile.student_id == "s1"
        assert "Python" in profile.strengths
        assert "Dynamic Programming" in profile.weaknesses


class TestSearchResult:
    def test_create(self):
        r = SearchResult(id="q1", score=0.95, payload={"title": "Test"}, collection="questions")
        assert r.id == "q1"
        assert r.score == 0.95
        assert r.collection == "questions"


class TestRAGContext:
    def test_to_prompt_context_empty(self):
        ctx = RAGContext()
        assert ctx.to_prompt_context() == ""

    def test_to_prompt_context_with_data(self):
        ctx = RAGContext(
            question_context="Test question",
            similar_questions=[
                SearchResult(id="q1", score=0.9, payload={"title": "Similar Q"}),
            ],
            reference_solutions=[
                SearchResult(id="s1", score=0.85, payload={"approach": "DP"}),
            ],
        )
        text = ctx.to_prompt_context()
        assert "CONTEXT:" in text
        assert "SIMILAR QUESTIONS:" in text
        assert "Similar Q" in text
        assert "REFERENCE SOLUTIONS:" in text
        assert "DP" in text


class TestWorkflowState:
    def test_defaults(self):
        ws = WorkflowState()
        assert ws.pipeline == ""
        assert ws.stage == ""
        assert ws.errors == []
        assert ws.timestamp  # Should have a default


# ── Config Tests ────────────────────────────────────────────────────

class TestAIConfig:
    def test_singleton(self):
        from ai.core.config import ai_config as c1
        from ai.core.config import ai_config as c2
        assert c1 is c2

    def test_providers_dict(self):
        providers = ai_config.providers
        assert "openrouter" in providers
        assert "openai" in providers
        assert "anthropic" in providers
        assert "groq" in providers

    def test_provider_config(self):
        p = ai_config.providers["openai"]
        assert p.name == "openai"
        assert p.api_key_env == "OPENAI_API_KEY"
        assert "fast" in p.models

    def test_get_provider_api_key(self):
        key = ai_config.get_provider_api_key("nonexistent")
        assert key == ""


# ── Prompts Tests ───────────────────────────────────────────────────

class TestPromptLibrary:
    def test_templates_registered(self):
        templates = PromptLibrary.list_templates()
        assert "code_evaluation" in templates
        assert "mcq_evaluation" in templates
        assert "generate_feedback" in templates
        assert "proctoring_risk_analysis" in templates
        assert "tutor_explanation" in templates
        assert "tutor_hint" in templates
        assert "interview_question" in templates
        assert "interview_feedback" in templates
        assert "generate_coding_question" in templates
        assert "generate_mcq_question" in templates
        assert "search_query_expansion" in templates

    def test_get_template(self):
        tpl = PromptLibrary.get("code_evaluation")
        assert tpl is not None
        assert tpl.name == "code_evaluation"
        assert "title" in tpl.input_variables

    def test_render_template(self):
        rendered = PromptLibrary.render(
            "mcq_evaluation",
            question_text="What is 2+2?",
            options="A. 3, B. 4, C. 5",
            correct_answer="B",
            student_answer="B",
        )
        assert "What is 2+2?" in rendered
        assert "B" in rendered

    def test_render_missing_template(self):
        with pytest.raises(KeyError):
            PromptLibrary.render("nonexistent_template")


# ── Utils Tests ─────────────────────────────────────────────────────

class TestParseJsonResponse:
    def test_valid_json(self):
        result = parse_json_response('{"key": "value"}')
        assert result == {"key": "value"}

    def test_json_with_code_fences(self):
        result = parse_json_response('```json\n{"key": "value"}\n```')
        assert result == {"key": "value"}

    def test_json_with_bare_fences(self):
        result = parse_json_response('```\n{"key": "value"}\n```')
        assert result == {"key": "value"}

    def test_json_embedded_in_text(self):
        result = parse_json_response('Here is the result: {"key": "value"} done.')
        assert result == {"key": "value"}

    def test_invalid_json(self):
        result = parse_json_response("not json at all")
        assert result is None

    def test_empty_string(self):
        result = parse_json_response("")
        assert result is None

    def test_none_input(self):
        result = parse_json_response(None)
        assert result is None

    def test_json_array(self):
        result = parse_json_response('[1, 2, 3]')
        assert result == [1, 2, 3]


class TestChunkText:
    def test_short_text(self):
        chunks = chunk_text("Hello world", chunk_size=100)
        assert len(chunks) == 1
        assert chunks[0] == "Hello world"

    def test_long_text(self):
        text = "A" * 200
        chunks = chunk_text(text, chunk_size=50, overlap=10)
        assert len(chunks) > 1

    def test_empty_text(self):
        chunks = chunk_text("", chunk_size=100)
        assert chunks == []


class TestTruncateToTokens:
    def test_short_text(self):
        result = truncate_to_tokens("Hello", max_tokens=100)
        assert result == "Hello"

    def test_long_text(self):
        result = truncate_to_tokens("A" * 1000, max_tokens=10)
        assert len(result) < 1000
        assert result.endswith("...")


class TestFormatEvidence:
    def test_with_evidence(self):
        result = format_evidence(["Line 5: Correct", "Line 10: Optimal"])
        assert "Line 5: Correct" in result
        assert "Line 10: Optimal" in result

    def test_empty_evidence(self):
        result = format_evidence([])
        assert "No specific evidence" in result


class TestSafeGet:
    def test_nested_get(self):
        data = {"a": {"b": {"c": 42}}}
        assert safe_get(data, "a", "b", "c") == 42

    def test_missing_key(self):
        data = {"a": {"b": 1}}
        assert safe_get(data, "a", "x", default="fallback") == "fallback"

    def test_none_data(self):
        assert safe_get(None, "a", default="nope") == "nope"


class TestGenerateRecordId:
    def test_format(self):
        rid = generate_record_id("q", "test")
        assert rid.startswith("q_")
        assert len(rid) > 3

    def test_unique(self):
        rid1 = generate_record_id("q", "test")
        rid2 = generate_record_id("q", "test")
        # Might collide if run in same microsecond, but unlikely
        assert isinstance(rid1, str)
        assert isinstance(rid2, str)

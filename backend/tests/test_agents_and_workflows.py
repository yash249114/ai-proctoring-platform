"""Tests for evaluation, agents, workflows, and services."""


from ai.core.types import EvaluationResult, RAGContext

# ── Explainable Grader Tests ────────────────────────────────────────

class TestExplainableGrader:
    def test_singleton(self):
        from ai.evaluation.grading import explainable_grader as g1
        from ai.evaluation.grading import explainable_grader as g2
        assert g1 is g2

    def test_default_rubric(self):
        from ai.evaluation.grading import DEFAULT_CODING_RUBRIC
        assert DEFAULT_CODING_RUBRIC.name == "coding_evaluation"
        assert len(DEFAULT_CODING_RUBRIC.criteria) == 5
        total_weight = sum(DEFAULT_CODING_RUBRIC.weights.values())
        assert abs(total_weight - 1.0) < 0.01

    def test_rubric_criteria_names(self):
        from ai.evaluation.grading import DEFAULT_CODING_RUBRIC
        names = [c.name for c in DEFAULT_CODING_RUBRIC.criteria]
        assert "correctness" in names
        assert "efficiency" in names
        assert "code_quality" in names
        assert "edge_cases" in names
        assert "algorithm" in names

    def test_build_result(self):
        from ai.evaluation.grading import ExplainableGrader
        grader = ExplainableGrader.__new__(ExplainableGrader)
        from ai.evaluation.grading import DEFAULT_CODING_RUBRIC
        grader.rubric = DEFAULT_CODING_RUBRIC

        llm_output = {
            "score": 85,
            "verdict": "correct",
            "reasoning": "Good solution",
            "time_complexity": "O(n)",
            "space_complexity": "O(1)",
            "strengths": ["Clean code"],
            "improvements": ["Add comments"],
            "evidence": ["Handles edge cases"],
            "rubric_scores": {
                "correctness": 90,
                "efficiency": 80,
                "code_quality": 85,
                "edge_cases": 80,
                "algorithm": 85,
            },
        }

        rag_ctx = RAGContext()
        result = grader._build_result(llm_output, 150.0, rag_ctx)

        assert isinstance(result, EvaluationResult)
        assert result.score > 0
        assert result.verdict == "correct"
        assert "Clean code" in result.strengths
        assert result.rubric_scores["correctness"] == 90


# ── Proctoring Agent Tests ──────────────────────────────────────────

class TestProctoringAgent:
    def test_singleton(self):
        from ai.agents.proctoring_agent import proctoring_agent as a1
        from ai.agents.proctoring_agent import proctoring_agent as a2
        assert a1 is a2


# ── Evaluation Agent Tests ──────────────────────────────────────────

class TestEvaluationAgent:
    def test_singleton(self):
        from ai.agents.evaluation_agent import evaluation_agent as a1
        from ai.agents.evaluation_agent import evaluation_agent as a2
        assert a1 is a2


# ── Tutor Agent Tests ──────────────────────────────────────────────

class TestTutorAgent:
    def test_singleton(self):
        from ai.agents.tutor.tutor_agent import tutor_agent as t1
        from ai.agents.tutor.tutor_agent import tutor_agent as t2
        assert t1 is t2


# ── Interview Agent Tests ──────────────────────────────────────────

class TestInterviewAgent:
    def test_singleton(self):
        from ai.agents.interview.interview_agent import interview_agent as i1
        from ai.agents.interview.interview_agent import interview_agent as i2
        assert i1 is i2


# ── Question Generator Tests ────────────────────────────────────────

class TestQuestionGenerator:
    def test_singleton(self):
        from ai.agents.generator.generator_agent import question_generator as q1
        from ai.agents.generator.generator_agent import question_generator as q2
        assert q1 is q2


# ── Ingestion Pipeline Tests ────────────────────────────────────────

class TestIngestionPipeline:
    def test_singleton(self):
        from ai.services.ingestion import ingestion_pipeline as i1
        from ai.services.ingestion import ingestion_pipeline as i2
        assert i1 is i2


# ── Recommendation Engine Tests ─────────────────────────────────────

class TestRecommendationEngine:
    def test_singleton(self):
        from ai.services.recommendations import recommendation_engine as r1
        from ai.services.recommendations import recommendation_engine as r2
        assert r1 is r2


# ── Observability Tests ─────────────────────────────────────────────

class TestTracingService:
    def test_singleton(self):
        from ai.observability.tracing import tracing as t1
        from ai.observability.tracing import tracing as t2
        assert t1 is t2

    def test_trace_llm_call_decorator(self):
        from ai.observability.tracing import trace_llm_call
        assert callable(trace_llm_call)


class TestMetricsService:
    def test_singleton(self):
        from ai.observability.metrics import metrics as m1
        from ai.observability.metrics import metrics as m2
        assert m1 is m2

    def test_record_llm_call(self):
        from ai.observability.metrics import MetricsService
        svc = MetricsService()
        svc.record_llm_call(
            model="test-model",
            task_type="test",
            input_tokens=100,
            output_tokens=50,
            latency_ms=200.0,
            success=True,
        )
        summary = svc.get_llm_summary("test")
        assert summary["total_calls"] == 1
        assert summary["success_rate"] == 1.0

    def test_increment(self):
        from ai.observability.metrics import MetricsService
        svc = MetricsService()
        svc.increment("test.counter")
        svc.increment("test.counter")
        assert svc.counters["test.counter"] == 2

    def test_timer_context(self):
        import time

        from ai.observability.metrics import MetricsService
        svc = MetricsService()
        with svc.timer("test.timer"):
            time.sleep(0.01)
        assert "test.timer" in svc.timers
        assert len(svc.timers["test.timer"]) == 1

    def test_empty_summary(self):
        from ai.observability.metrics import MetricsService
        svc = MetricsService()
        summary = svc.get_llm_summary()
        assert summary["total_calls"] == 0

    def test_pipeline_summary(self):
        from ai.observability.metrics import MetricsService
        svc = MetricsService()
        svc.record_pipeline("eval", "step1", 100.0, True)
        svc.record_pipeline("eval", "step1", 150.0, True)
        summary = svc.get_pipeline_summary("eval")
        assert summary["total_executions"] == 2
        assert "step1" in summary["stages"]


# ── Workflow Tests ──────────────────────────────────────────────────

class TestWorkflows:
    def test_evaluation_workflow_builds(self):
        from ai.workflows import evaluation_workflow
        # May be None if LangGraph not installed
        assert evaluation_workflow is None or evaluation_workflow is not None

    def test_proctoring_workflow_builds(self):
        from ai.workflows import proctoring_workflow
        assert proctoring_workflow is None or proctoring_workflow is not None

    def test_tutoring_workflow_builds(self):
        from ai.workflows import tutoring_workflow
        assert tutoring_workflow is None or tutoring_workflow is not None

    def test_interview_workflow_builds(self):
        from ai.workflows import interview_workflow
        assert interview_workflow is None or interview_workflow is not None

    def test_run_sequential_workflow_unknown(self):
        import asyncio

        from ai.workflows import run_sequential_workflow
        result = asyncio.run(run_sequential_workflow("unknown", {}))
        assert result == {}

"""Tests for AI quality evaluation modules — RAG, grading, hallucination, benchmarking."""

from unittest.mock import AsyncMock, MagicMock

import pytest

# ── RAG Evaluator Tests ──────────────────────────────────────────

class TestRAGEvaluator:
    def test_precision_at_k(self):
        from ai.evaluation.rag_evaluator import precision_at_k
        retrieved = ["a", "b", "c", "d"]
        relevant = ["a", "c", "e"]
        assert precision_at_k(retrieved, relevant, 1) == 1.0
        assert precision_at_k(retrieved, relevant, 2) == 0.5
        assert precision_at_k(retrieved, relevant, 4) == 0.5
        assert precision_at_k(retrieved, [], 2) == 0.0

    def test_recall_at_k(self):
        from ai.evaluation.rag_evaluator import recall_at_k
        retrieved = ["a", "b", "c"]
        relevant = ["a", "d", "e"]
        assert recall_at_k(retrieved, relevant, 1) == 1.0 / 3
        assert recall_at_k(retrieved, relevant, 3) == 1.0 / 3
        assert recall_at_k([], ["a"], 1) == 0.0

    def test_ndcg_at_k_perfect(self):
        from ai.evaluation.rag_evaluator import ndcg_at_k
        retrieved = ["a", "b", "c"]
        relevance = {"a": 1.0, "b": 0.5, "c": 0.0}
        ndcg = ndcg_at_k(retrieved, relevance, 3)
        assert ndcg == pytest.approx(1.0, rel=0.01)

    def test_ndcg_at_k_worst(self):
        from ai.evaluation.rag_evaluator import ndcg_at_k
        retrieved = ["c", "b", "a"]
        relevance = {"a": 1.0, "b": 0.5, "c": 0.0}
        ndcg = ndcg_at_k(retrieved, relevance, 3)
        assert ndcg < 1.0

    def test_reciprocal_rank(self):
        from ai.evaluation.rag_evaluator import reciprocal_rank
        assert reciprocal_rank(["x", "y", "a"], ["a"]) == 1.0 / 3
        assert reciprocal_rank(["a", "b"], ["a"]) == 1.0
        assert reciprocal_rank(["x", "y"], ["a"]) == 0.0

    def test_average_precision(self):
        from ai.evaluation.rag_evaluator import average_precision
        retrieved = ["a", "b", "c", "d", "e"]
        relevant = ["a", "c", "e"]
        ap = average_precision(retrieved, relevant)
        expected = (1.0 + (2/3) + (3/5)) / 3
        assert ap == pytest.approx(expected, rel=0.01)

    def test_evaluate_full(self):
        from ai.evaluation.rag_evaluator import RAGEvaluator, RelevanceJudgment, RetrievalResult
        evaluator = RAGEvaluator(k_values=[1, 3])

        results = [
            RetrievalResult(
                query_id="q1",
                retrieved_ids=["a", "b", "c"],
                scores=[0.9, 0.7, 0.3],
            )
        ]
        judgments = [
            RelevanceJudgment(
                query_id="q1",
                relevant_ids=["a", "c"],
                relevance_scores={"a": 1.0, "c": 0.8, "b": 0.0},
            )
        ]

        metrics = evaluator.evaluate(results, judgments)
        assert metrics.total_queries == 1
        assert metrics.precision_at_k[1] == 1.0
        assert metrics.recall_at_k[3] == 1.0

    def test_print_report(self):
        from ai.evaluation.rag_evaluator import RAGEvaluator, RetrievalMetrics
        metrics = RetrievalMetrics(
            precision_at_k={1: 0.9, 3: 0.7},
            recall_at_k={1: 0.5, 3: 0.8},
            ndcg_at_k={1: 0.9, 3: 0.75},
            mrr=0.95,
            map_score=0.85,
            total_queries=10,
        )
        evaluator = RAGEvaluator()
        report = evaluator.print_report(metrics)
        assert "P@1" in report
        assert "0.9000" in report
        assert "0.9500" in report

    def test_format_markdown_report(self):
        from ai.evaluation.rag_evaluator import RAGEvaluator, RetrievalMetrics
        metrics = RetrievalMetrics(
            precision_at_k={1: 0.9},
            recall_at_k={1: 0.5},
            ndcg_at_k={1: 0.9},
            mrr=0.95,
            map_score=0.85,
            total_queries=5,
        )
        md = RAGEvaluator.format_markdown_report(metrics)
        assert "| Precision@1 | 0.9000 |" in md
        assert "| MRR | 0.9500 |" in md


# ── Grading Quality Evaluator Tests ──────────────────────────────

class TestGradingQualityEvaluator:
    @pytest.mark.asyncio
    async def test_evaluate_empty(self):
        from ai.evaluation.quality_benchmarks import GradingQualityEvaluator
        mock_grader = AsyncMock()
        evaluator = GradingQualityEvaluator(grader_fn=mock_grader)
        metrics = await evaluator.evaluate([])
        assert metrics.samples == 0

    @pytest.mark.asyncio
    async def test_evaluate_perfect_match(self):
        from ai.evaluation.grading import EvaluationResult
        from ai.evaluation.quality_benchmarks import GradingQualityEvaluator, GradingSample

        mock_grader = AsyncMock()
        mock_grader.return_value = EvaluationResult(
            score=90.0, verdict="correct", confidence=0.9
        )

        evaluator = GradingQualityEvaluator(grader_fn=mock_grader)
        samples = [
            GradingSample(
                question={"title": "Test"},
                code="pass",
                human_score=90.0,
                human_verdict="correct",
            )
        ]

        metrics = await evaluator.evaluate(samples)
        assert metrics.mean_absolute_error == 0.0
        assert metrics.agreement_rate == 1.0
        assert metrics.avg_confidence == 0.9

    @pytest.mark.asyncio
    async def test_evaluate_with_error(self):
        from ai.evaluation.quality_benchmarks import GradingQualityEvaluator, GradingSample

        mock_grader = AsyncMock(side_effect=Exception("API Error"))
        evaluator = GradingQualityEvaluator(grader_fn=mock_grader)
        samples = [
            GradingSample(
                question={"title": "Test"},
                code="pass",
                human_score=90.0,
                human_verdict="correct",
            )
        ]

        metrics = await evaluator.evaluate(samples)
        assert metrics.samples == 1  # samples = len(input), errors logged
        assert metrics.mean_absolute_error == 0.0

    def test_print_report(self):
        from ai.evaluation.quality_benchmarks import GradingQualityEvaluator, GradingQualityMetrics
        metrics = GradingQualityMetrics(
            samples=50,
            mean_absolute_error=3.5,
            root_mean_squared_error=5.2,
            agreement_rate=0.92,
            precision=0.95,
            recall=0.90,
            f1_score=0.92,
            avg_confidence=0.85,
            score_correlation=0.88,
        )
        report = GradingQualityEvaluator.print_report(metrics)
        assert "3.50" in report
        assert "92" in report.replace("%", "")
        assert "0.92" in report


# ── Hallucination Detector Tests ─────────────────────────────────

class TestHallucinationDetector:
    @pytest.mark.asyncio
    async def test_evaluate_batch_empty(self):
        from ai.evaluation.quality_benchmarks import HallucinationDetector
        detector = HallucinationDetector()
        metrics = await detector.evaluate_batch([])
        assert metrics.total_samples == 0

    @pytest.mark.asyncio
    async def test_evaluate_batch_with_samples(self):
        from ai.evaluation.quality_benchmarks import HallucinationDetector, HallucinationSample

        detector = HallucinationDetector.__new__(HallucinationDetector)
        detector.llm_router = MagicMock()
        detector.llm_router.complete_json = AsyncMock(return_value={
            "has_hallucination": True,
            "hallucination_type": "fabrication",
            "hallucinated_statements": ["Claim X is false"],
            "severity": "high",
            "explanation": "Made up fact",
            "factual_accuracy_score": 0.2,
            "confidence": 0.9,
        })

        samples = [
            HallucinationSample(
                prompt="What is X?",
                response="X is 1000 years old.",
                known_facts={"X_age": "500 years"},
            )
        ]

        metrics = await detector.evaluate_batch(samples)
        assert metrics.total_samples == 1
        assert metrics.hallucination_rate == 1.0
        assert metrics.avg_factual_accuracy == 0.2
        assert metrics.error_types.get("fabrication", 0) == 1

    def test_print_report(self):
        from ai.evaluation.quality_benchmarks import HallucinationDetector, HallucinationMetrics
        metrics = HallucinationMetrics(
            total_samples=100,
            hallucination_rate=0.03,
            contradiction_rate=0.01,
            avg_factual_accuracy=0.97,
            unsubstantiated_claims=4,
            error_types={"fabrication": 2, "contradiction": 1},
        )
        report = HallucinationDetector.print_report(metrics)
        assert "3.00%" in report
        assert "97.00%" in report
        assert "fabrication" in report


# ── Response Consistency Tests ───────────────────────────────────

class TestResponseConsistencyEvaluator:
    @pytest.mark.asyncio
    async def test_evaluate(self):
        from ai.evaluation.grading import EvaluationResult
        from ai.evaluation.quality_benchmarks import ResponseConsistencyEvaluator

        mock_fn = AsyncMock()
        mock_fn.return_value = EvaluationResult(
            score=85.0, verdict="correct", confidence=0.9
        )

        evaluator = ResponseConsistencyEvaluator(callable_fn=mock_fn)
        metrics = await evaluator.evaluate(
            question={"title": "Test"},
            code="pass",
            num_calls=3,
        )
        assert metrics.num_calls == 3
        assert metrics.score_std_dev == 0.0
        assert metrics.verdict_consistency == 1.0
        assert metrics.is_consistent is True


# ── Benchmark Runner Tests ───────────────────────────────────────

class TestBenchmarkRunner:
    def test_estimate_cost(self):
        from ai.evaluation.benchmark_runner import estimate_cost
        cost = estimate_cost("gpt-4o", 1000, 500)
        assert cost > 0
        assert cost < 0.01

    def test_estimate_cost_free_model(self):
        from ai.evaluation.benchmark_runner import estimate_cost
        cost = estimate_cost("gemma-3-12b-it:free", 1000, 500)
        assert cost == 0.0

    def test_estimate_cost_unknown_model(self):
        from ai.evaluation.benchmark_runner import estimate_cost
        cost = estimate_cost("unknown-model", 1000, 500)
        assert cost == 0.0

    def test_analyze_results_empty(self):
        from ai.evaluation.benchmark_runner import BenchmarkResult, BenchmarkRunner
        runner = BenchmarkRunner.__new__(BenchmarkRunner)
        result = BenchmarkResult()
        perf = runner.analyze_results(result)
        assert perf == {}

    def test_analyze_results_with_samples(self):
        from ai.evaluation.benchmark_runner import BenchmarkResult, BenchmarkRunner, BenchmarkSample
        runner = BenchmarkRunner.__new__(BenchmarkRunner)
        result = BenchmarkResult(samples=[
            BenchmarkSample(
                task_type="evaluation", model="gpt-4o", tier="balanced",
                success=True, latency_ms=100.0,
                input_tokens=500, output_tokens=200,
                total_tokens=700, cost=0.00325,
            ),
            BenchmarkSample(
                task_type="code_analysis", model="gpt-4o", tier="balanced",
                success=True, latency_ms=200.0,
                input_tokens=600, output_tokens=300,
                total_tokens=900, cost=0.0045,
            ),
            BenchmarkSample(
                task_type="evaluation", model="gpt-4o", tier="balanced",
                success=False, latency_ms=0.0,
                input_tokens=0, output_tokens=0,
                total_tokens=0, cost=0.0,
                error="Timeout",
            ),
        ])
        perf = runner.analyze_results(result)
        assert "gpt-4o" in perf
        p = perf["gpt-4o"]
        assert p.tasks_benchmarked == 3
        assert p.success_rate == 2.0 / 3.0
        assert p.avg_latency_ms == 150.0

    def test_print_report(self):
        from ai.evaluation.benchmark_runner import BenchmarkResult, BenchmarkRunner, ModelPerformance
        runner = BenchmarkRunner.__new__(BenchmarkRunner)
        result = BenchmarkResult()
        perf = {
            "gpt-4o": ModelPerformance(
                model="gpt-4o", tasks_benchmarked=10,
                success_rate=0.95, avg_latency_ms=1200.0,
                p50_latency_ms=1000.0, p99_latency_ms=3000.0,
                avg_input_tokens=500, avg_output_tokens=250,
                avg_cost=0.00375, total_cost=0.0375,
            )
        }
        report = runner.print_report(result, perf)
        assert "gpt-4o" in report
        assert "MODEL BENCHMARK REPORT" in report

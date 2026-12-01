"""Model benchmarking suite — measure latency, token usage, cost, quality.

Benchmarks every configured model across every task type
and produces a structured comparison report.
"""

from __future__ import annotations

import asyncio
import json
import logging
import statistics
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from ai.core.config import ai_config
from ai.core.types import TaskType, ModelTier

logger = logging.getLogger(__name__)


# ── Cost Models (per 1M tokens, USD) ─────────────────────────────

MODEL_PRICING: Dict[str, Dict[str, float]] = {
    "gpt-4o": {"input": 2.50, "output": 10.00},
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "claude-sonnet-4-20250514": {"input": 3.00, "output": 15.00},
    "claude-3-haiku": {"input": 0.25, "output": 1.25},
    "deepseek-coder": {"input": 0.14, "output": 0.28},
    "gemma-3-12b-it:free": {"input": 0.00, "output": 0.00},
    "llama-3.1-8b-instant": {"input": 0.10, "output": 0.40},
    "llama-3.1-70b-versatile": {"input": 0.59, "output": 0.79},
}


def estimate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    pricing = MODEL_PRICING.get(model)
    if pricing is None:
        for key in MODEL_PRICING:
            if key in model:
                pricing = MODEL_PRICING[key]
                break
    if pricing is None:
        return 0.0
    input_cost = (input_tokens / 1_000_000) * pricing["input"]
    output_cost = (output_tokens / 1_000_000) * pricing["output"]
    return round(input_cost + output_cost, 6)


# ── Benchmark Data Structures ────────────────────────────────────

@dataclass
class BenchmarkSample:
    task_type: str
    model: str
    tier: str
    success: bool
    latency_ms: float
    input_tokens: int
    output_tokens: int
    total_tokens: int
    cost: float
    error: str = ""


@dataclass
class BenchmarkResult:
    samples: List[BenchmarkSample] = field(default_factory=list)
    start_time: str = ""
    end_time: str = ""

    @property
    def by_model(self) -> Dict[str, List[BenchmarkSample]]:
        grouped: Dict[str, List[BenchmarkSample]] = {}
        for s in self.samples:
            grouped.setdefault(s.model, []).append(s)
        return grouped

    @property
    def by_task(self) -> Dict[str, List[BenchmarkSample]]:
        grouped: Dict[str, List[BenchmarkSample]] = {}
        for s in self.samples:
            grouped.setdefault(s.task_type, []).append(s)
        return grouped


@dataclass
class ModelPerformance:
    model: str
    tasks_benchmarked: int = 0
    success_rate: float = 0.0
    avg_latency_ms: float = 0.0
    p50_latency_ms: float = 0.0
    p99_latency_ms: float = 0.0
    avg_input_tokens: int = 0
    avg_output_tokens: int = 0
    avg_cost: float = 0.0
    total_cost: float = 0.0


# ── Benchmark Runner ─────────────────────────────────────────────

# Test prompts for each task type
BENCHMARK_PROMPTS: Dict[str, str] = {
    TaskType.EVALUATION: "Evaluate this Python code for a Two Sum problem:\n\n```python\ndef two_sum(nums, target):\n    seen = {}\n    for i, n in enumerate(nums):\n        complement = target - n\n        if complement in seen:\n            return [seen[complement], i]\n        seen[n] = i\n    return []\n```\n\nProvide a score, verdict, and rubric breakdown.",
    TaskType.CODE_ANALYSIS: "Analyze the time complexity, space complexity, and code quality of:\n\n```python\ndef fibonacci(n):\n    if n <= 1:\n        return n\n    return fibonacci(n-1) + fibonacci(n-2)\n```",
    TaskType.FEEDBACK: "Generate constructive feedback for a student who submitted a correct but inefficient solution to finding the maximum subarray sum using O(n^3) brute force.",
    TaskType.GRADING: "Grade this answer: What is the time complexity of quicksort? Answer: O(n log n) on average, O(n^2) worst case. The answer is correct and mentions both cases.",
    TaskType.TUTORING: "Explain how dynamic programming works to a beginner who knows basic recursion but not memoization. Use the Fibonacci example.",
    TaskType.INTERVIEW: "Generate a technical interview question for a mid-level Python backend developer. Focus on system design.",
    TaskType.QUESTION_GEN: "Generate a medium-difficulty coding question about binary trees for a Python assessment.",
    TaskType.SIMPLIFICATION: "Explain how a hash table works in simple terms for a non-technical person.",
    TaskType.PROCTORING: "Analyze these proctoring signals: tab_switches=3, phone_detections=1, face_away_events=2, session_duration_min=30. Assess risk.",
    TaskType.SEARCH: "Expand this search query for better semantic retrieval: 'Python list comprehension vs generator expression performance'",
}


class BenchmarkRunner:
    """Run model benchmarks across all task types."""

    def __init__(self, llm_router=None):
        from ai.llm.router import llm_router as default_router
        self.llm_router = llm_router or default_router

    async def benchmark_model(
        self,
        model: str,
        tier: ModelTier,
        num_runs: int = 3,
    ) -> List[BenchmarkSample]:
        samples: List[BenchmarkSample] = []

        for task_type_str, prompt in BENCHMARK_PROMPTS.items():
            for run in range(num_runs):
                messages = [{"role": "user", "content": prompt}]
                start = time.perf_counter()
                error = ""
                success = False
                input_tokens = 0
                output_tokens = 0

                try:
                    result = await self.llm_router.complete(
                        task=task_type_str if isinstance(task_type_str, TaskType) else TaskType(task_type_str),
                        messages=messages,
                        tier=tier,
                        temperature=0.1,
                        max_tokens=500,
                    )
                    latency = (time.perf_counter() - start) * 1000
                    content = result.get("content", "")
                    success = True
                    usage = result.get("usage", {})
                    input_tokens = usage.get("prompt_tokens", 0)
                    output_tokens = usage.get("completion_tokens", 0)
                except Exception as e:
                    latency = (time.perf_counter() - start) * 1000
                    error = str(e)[:200]

                total_tokens = input_tokens + output_tokens
                cost = estimate_cost(model, input_tokens, output_tokens)

                samples.append(BenchmarkSample(
                    task_type=str(task_type_str),
                    model=model,
                    tier=tier.value if hasattr(tier, 'value') else str(tier),
                    success=success,
                    latency_ms=round(latency, 2),
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    total_tokens=total_tokens,
                    cost=cost,
                    error=error,
                ))

        return samples

    async def run_full_benchmark(
        self,
        providers: Optional[List[str]] = None,
        tiers: Optional[List[ModelTier]] = None,
        num_runs: int = 2,
    ) -> BenchmarkResult:
        result = BenchmarkResult(
            start_time=datetime.now(timezone.utc).isoformat()
        )

        if providers is None:
            providers = list(ai_config.providers.keys())
        if tiers is None:
            tiers = list(ModelTier)

        for provider in providers:
            pconfig = ai_config.providers.get(provider)
            if not pconfig:
                continue

            api_key = ai_config.get_provider_api_key(provider)
            if not api_key:
                logger.info("Skipping %s — no API key configured", provider)
                continue

            for tier in tiers:
                model = pconfig.models.get(tier.value)
                if not model:
                    continue

                model_str = f"{provider}/{model}" if provider != "openai" else model
                logger.info("Benchmarking %s (%s tier)", model_str, tier.value)

                samples = await self.benchmark_model(model_str, tier, num_runs)
                result.samples.extend(samples)

        result.end_time = datetime.now(timezone.utc).isoformat()
        return result

    @staticmethod
    def analyze_results(result: BenchmarkResult) -> Dict[str, ModelPerformance]:
        perf: Dict[str, ModelPerformance] = {}

        for model, samples in result.by_model.items():
            successes = [s for s in samples if s.success]
            latencies = [s.latency_ms for s in successes]
            costs = [s.cost for s in successes]
            input_tokens = [s.input_tokens for s in successes]
            output_tokens = [s.output_tokens for s in successes]

            p = ModelPerformance(model=model)
            p.tasks_benchmarked = len(samples)
            p.success_rate = len(successes) / len(samples) if samples else 0.0

            if latencies:
                p.avg_latency_ms = statistics.mean(latencies)
                latencies_sorted = sorted(latencies)
                p.p50_latency_ms = latencies_sorted[len(latencies_sorted) // 2]
                p.p99_latency_ms = latencies_sorted[
                    min(int(len(latencies_sorted) * 0.99), len(latencies_sorted) - 1)
                ]

            if input_tokens:
                p.avg_input_tokens = int(statistics.mean(input_tokens))
            if output_tokens:
                p.avg_output_tokens = int(statistics.mean(output_tokens))

            if costs:
                p.total_cost = round(sum(costs), 4)
                p.avg_cost = round(statistics.mean(costs), 6)

            perf[model] = p

        return perf

    @staticmethod
    def print_report(
        result: BenchmarkResult,
        perf: Dict[str, ModelPerformance],
    ) -> str:
        lines = [
            "=" * 80,
            "MODEL BENCHMARK REPORT",
            "=" * 80,
            f"Started: {result.start_time}",
            f"Ended:   {result.end_time}",
            f"Total samples: {len(result.samples)}",
            "",
            "─" * 80,
            f"{'Model':<40} {'Tasks':>5} {'SRate':>6} {'Lat(ms)':>8} "
            f"{'P50':>8} {'P99':>8} {'InTok':>6} {'OutTok':>6} {'Cost':>8}",
            "─" * 80,
        ]

        for model in sorted(perf.keys()):
            p = perf[model]
            lines.append(
                f"{model:<40} {p.tasks_benchmarked:>5} "
                f"{p.success_rate:>5.0%} "
                f"{p.avg_latency_ms:>8.1f} "
                f"{p.p50_latency_ms:>8.1f} "
                f"{p.p99_latency_ms:>8.1f} "
                f"{p.avg_input_tokens:>6} "
                f"{p.avg_output_tokens:>6} "
                f"${p.avg_cost:<7.5f}"
            )

        total_cost = sum(p.total_cost for p in perf.values())
        lines.extend([
            "─" * 80,
            f"{'TOTAL COST':<40} {'':>5} {'':>6} {'':>8} "
            f"{'':>8} {'':>8} {'':>6} {'':>6} ${total_cost:<7.4f}",
            "=" * 80,
        ])

        return "\n".join(lines)

    @staticmethod
    def format_markdown_report(
        result: BenchmarkResult,
        perf: Dict[str, ModelPerformance],
    ) -> str:
        lines = [
            "## Model Benchmark Report",
            "",
            f"- **Started:** {result.start_time}",
            f"- **Ended:** {result.end_time}",
            f"- **Total samples:** {len(result.samples)}",
            "",
            "| Model | Tasks | Success Rate | Avg Latency (ms) | P50 (ms) | P99 (ms) | Avg Input Tokens | Avg Output Tokens | Avg Cost | Total Cost |",
            "|-------|-------|-------------|------------------|----------|----------|-----------------|------------------|----------|------------|",
        ]

        for model in sorted(perf.keys()):
            p = perf[model]
            lines.append(
                f"| {model} | {p.tasks_benchmarked} | "
                f"{p.success_rate:.0%} | "
                f"{p.avg_latency_ms:.1f} | "
                f"{p.p50_latency_ms:.1f} | "
                f"{p.p99_latency_ms:.1f} | "
                f"{p.avg_input_tokens} | "
                f"{p.avg_output_tokens} | "
                f"${p.avg_cost:.5f} | "
                f"${p.total_cost:.4f} |"
            )

        total_cost = sum(p.total_cost for p in perf.values())
        lines.append(f"| **TOTAL** | | | | | | | | | **${total_cost:.4f}** |")

        return "\n".join(lines)

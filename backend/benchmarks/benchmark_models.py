"""Command-line model benchmark runner.

Usage:
    python -m backend.benchmarks.benchmark_models [--providers openrouter openai]
"""

import asyncio
import argparse
import logging
import sys

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


async def main():
    parser = argparse.ArgumentParser(description="AI Model Benchmark Runner")
    parser.add_argument(
        "--providers",
        nargs="+",
        default=None,
        help="Providers to benchmark (default: all with API keys)",
    )
    parser.add_argument(
        "--tiers",
        nargs="+",
        default=None,
        choices=["fast", "balanced", "premium", "code"],
        help="Tiers to benchmark (default: all)",
    )
    parser.add_argument(
        "--runs",
        type=int,
        default=2,
        help="Number of runs per model/task (default: 2)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output file for JSON results (default: stdout only)",
    )
    args = parser.parse_args()

    from ai.core.types import ModelTier
    from ai.evaluation.benchmark_runner import BenchmarkRunner

    tiers = None
    if args.tiers:
        tiers = [ModelTier(t) for t in args.tiers]

    runner = BenchmarkRunner()

    print("=" * 80)
    print("AI MODEL BENCHMARK SUITE")
    print("=" * 80)
    print()

    try:
        result = await runner.run_full_benchmark(
            providers=args.providers,
            tiers=tiers,
            num_runs=args.runs,
        )

        perf = runner.analyze_results(result)
        report = runner.print_report(result, perf)
        print(report)

        if args.output:
            import json
            from datetime import datetime

            output = {
                "timestamp": datetime.now().isoformat(),
                "samples": [
                    {
                        "task_type": s.task_type,
                        "model": s.model,
                        "tier": s.tier,
                        "success": s.success,
                        "latency_ms": s.latency_ms,
                        "input_tokens": s.input_tokens,
                        "output_tokens": s.output_tokens,
                        "total_tokens": s.total_tokens,
                        "cost": s.cost,
                        "error": s.error,
                    }
                    for s in result.samples
                ],
                "performance": {
                    model: {
                        "tasks": p.tasks_benchmarked,
                        "success_rate": p.success_rate,
                        "avg_latency_ms": p.avg_latency_ms,
                        "p50_latency_ms": p.p50_latency_ms,
                        "p99_latency_ms": p.p99_latency_ms,
                        "avg_cost": p.avg_cost,
                        "total_cost": p.total_cost,
                    }
                    for model, p in perf.items()
                },
            }
            with open(args.output, "w") as f:
                json.dump(output, f, indent=2)
            print(f"\nResults saved to: {args.output}")

    except Exception as e:
        logger.error("Benchmark failed: %s", e)
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())

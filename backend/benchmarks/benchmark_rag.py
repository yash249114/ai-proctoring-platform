"""RAG retrieval quality benchmark using synthetic ground-truth data.

Usage:
    python -m backend.benchmarks.benchmark_rag [--output report.md]
"""

import asyncio
import argparse
import logging

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


SAMPLE_JUDGMENTS = [
    {
        "query_id": "two_sum_python",
        "query": "Python solution for Two Sum problem using hash map",
        "relevant_ids": ["hashmap_solution"],
        "relevance_scores": {
            "hashmap_solution": 1.0,
            "brute_force_two_sum": 0.5,
        },
    },
    {
        "query_id": "fibonacci_dp",
        "query": "Fibonacci sequence using dynamic programming",
        "relevant_ids": ["dp_fibonacci", "memoization_fib"],
        "relevance_scores": {
            "dp_fibonacci": 1.0,
            "memoization_fib": 0.8,
            "recursive_fib": 0.3,
        },
    },
    {
        "query_id": "quicksort_algorithm",
        "query": "Quicksort implementation and complexity analysis",
        "relevant_ids": ["quicksort_recursive", "quicksort_iterative"],
        "relevance_scores": {
            "quicksort_recursive": 1.0,
            "quicksort_iterative": 0.9,
            "bubble_sort": 0.0,
        },
    },
]


async def main():
    parser = argparse.ArgumentParser(description="RAG Quality Benchmark")
    parser.add_argument("--output", type=str, default=None, help="Output file path")
    args = parser.parse_args()

    from ai.evaluation.rag_evaluator import (
        RAGEvaluator,
        RetrievalResult,
        RelevanceJudgment,
    )

    # Convert to structured data
    judgments = [
        RelevanceJudgment(
            query_id=j["query_id"],
            relevant_ids=j["relevant_ids"],
            relevance_scores=j["relevance_scores"],
        )
        for j in SAMPLE_JUDGMENTS
    ]

    # Simulate retrieval results with different quality levels
    results = [
        RetrievalResult(
            query_id="two_sum_python",
            retrieved_ids=["hashmap_solution", "brute_force_two_sum"],
            scores=[0.95, 0.60],
        ),
        RetrievalResult(
            query_id="fibonacci_dp",
            retrieved_ids=["dp_fibonacci", "recursive_fib", "memoization_fib"],
            scores=[0.92, 0.45, 0.78],
        ),
        RetrievalResult(
            query_id="quicksort_algorithm",
            retrieved_ids=["quicksort_recursive", "bubble_sort", "quicksort_iterative"],
            scores=[0.90, 0.20, 0.85],
        ),
    ]

    evaluator = RAGEvaluator(k_values=[1, 3, 5])
    metrics = evaluator.evaluate(results, judgments)

    report = evaluator.print_report(metrics)
    print(report)

    if args.output:
        markdown = evaluator.format_markdown_report(metrics)
        with open(args.output, "w") as f:
            f.write(markdown)
        print(f"Report saved to: {args.output}")


if __name__ == "__main__":
    asyncio.run(main())

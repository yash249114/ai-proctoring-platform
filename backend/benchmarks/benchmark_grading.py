"""Grading quality benchmark using mock ground-truth data.

Usage:
    python -m backend.benchmarks.benchmark_grading [--output report.md]
"""

import asyncio
import argparse
import logging

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


SAMPLE_GRADING_DATA = [
    {
        "question": {
            "title": "Two Sum",
            "description": "Given an array of integers nums and an integer target, return indices of the two numbers that add up to target.",
            "constraints": "2 <= nums.length <= 10^4",
            "sample_input": "[2, 7, 11, 15], 9",
            "sample_output": "[0, 1]",
        },
        "code": "def two_sum(nums, target):\n    seen = {}\n    for i, n in enumerate(nums):\n        if target - n in seen:\n            return [seen[target - n], i]\n        seen[n] = i\n    return []",
        "human_score": 95.0,
        "human_verdict": "correct",
    },
    {
        "question": {
            "title": "FizzBuzz",
            "description": "Print numbers 1 to n, but for multiples of 3 print Fizz, for multiples of 5 print Buzz, for multiples of both print FizzBuzz.",
            "constraints": "1 <= n <= 10^4",
        },
        "code": "def fizzbuzz(n):\n    result = []\n    for i in range(1, n + 1):\n        if i % 15 == 0:\n            result.append('FizzBuzz')\n        elif i % 3 == 0:\n            result.append('Fizz')\n        elif i % 5 == 0:\n            result.append('Buzz')\n        else:\n            result.append(str(i))\n    return result",
        "human_score": 90.0,
        "human_verdict": "correct",
    },
    {
        "question": {
            "title": "Reverse String",
            "description": "Reverse a string in-place with O(1) extra memory.",
            "constraints": "1 <= len(s) <= 10^5",
        },
        "code": "def reverse_string(s):\n    s.reverse()",
        "human_score": 80.0,
        "human_verdict": "correct",
    },
    {
        "question": {
            "title": "Palindrome Check",
            "description": "Check if a string is a palindrome.",
        },
        "code": "def is_palindrome(s):\n    return s == s[::-1]",
        "human_score": 85.0,
        "human_verdict": "correct",
    },
]


async def main():
    parser = argparse.ArgumentParser(description="Grading Quality Benchmark")
    parser.add_argument("--output", type=str, default=None, help="Output file path")
    args = parser.parse_args()

    from ai.evaluation.quality_benchmarks import (
        GradingQualityEvaluator,
        GradingSample,
        ResponseConsistencyEvaluator,
    )
    from ai.evaluation.grading import explainable_grader

    # Grading accuracy
    print("=" * 72)
    print("GRADING QUALITY EVALUATION")
    print("=" * 72)

    evaluator = GradingQualityEvaluator(
        grader_fn=explainable_grader.grade_coding
    )

    samples = [
        GradingSample(
            question=s["question"],
            code=s["code"],
            human_score=s["human_score"],
            human_verdict=s["human_verdict"],
        )
        for s in SAMPLE_GRADING_DATA
    ]

    try:
        metrics = await evaluator.evaluate(samples)
        print(GradingQualityEvaluator.print_report(metrics))
    except Exception as e:
        logger.warning("Grading evaluation requires API keys: %s", e)

    # Response consistency
    print("=" * 72)
    print("RESPONSE CONSISTENCY EVALUATION")
    print("=" * 72)

    consistency = ResponseConsistencyEvaluator(
        callable_fn=explainable_grader.grade_coding
    )

    try:
        con_metrics = await consistency.evaluate(
            question=SAMPLE_GRADING_DATA[0]["question"],
            code=SAMPLE_GRADING_DATA[0]["code"],
            num_calls=3,
        )
        print(ResponseConsistencyEvaluator.print_report(con_metrics))
    except Exception as e:
        logger.warning("Consistency evaluation requires API keys: %s", e)


if __name__ == "__main__":
    asyncio.run(main())

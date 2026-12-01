# AI Evaluation Guide

## Overview

This guide explains how to evaluate AI quality across four dimensions:
1. **RAG Quality** — How well does the retrieval system find relevant content?
2. **Grading Quality** — How accurate are AI grades compared to human graders?
3. **Hallucination Rate** — How often does the AI make up or contradict facts?
4. **Model Performance** — How fast and cost-effective are different models?

## Prerequisites

```bash
pip install -r backend/requirements.txt
```

## 1. RAG Quality Evaluation

The `RAGEvaluator` measures retrieval precision, recall, and ranking quality.

### Metrics
- **Precision@K**: Fraction of retrieved documents that are relevant
- **Recall@K**: Fraction of relevant documents that were retrieved
- **NDCG@K**: Normalized Discounted Cumulative Gain (accounts for ranking order)
- **MRR**: Mean Reciprocal Rank (how early is the first relevant result?)
- **MAP**: Mean Average Precision

### Usage

```python
from ai.evaluation.rag_evaluator import RAGEvaluator, RetrievalResult, RelevanceJudgment

evaluator = RAGEvaluator(k_values=[1, 3, 5, 10])

judgments = [
    RelevanceJudgment(
        query_id="q1",
        relevant_ids=["doc1", "doc3"],
        relevance_scores={"doc1": 1.0, "doc3": 0.8, "doc2": 0.0},
    )
]

results = [
    RetrievalResult(
        query_id="q1",
        retrieved_ids=["doc1", "doc2", "doc4"],
        scores=[0.95, 0.70, 0.30],
    )
]

metrics = evaluator.evaluate(results, judgments)
print(evaluator.print_report(metrics))
```

### Creating a Ground-Truth Dataset

Create a JSON file with relevance judgments:

```json
{
  "judgments": [
    {
      "query_id": "two_sum_python",
      "query": "Find two numbers that add to target",
      "relevant_ids": ["hashmap_solution", "brute_force_two_sum"],
      "relevance_scores": {
        "hashmap_solution": 1.0,
        "brute_force_two_sum": 0.5,
        "sorting_algorithm": 0.0
      }
    }
  ]
}
```

### Interpreting Results

| Metric | Excellent | Good | Needs Improvement |
|--------|-----------|------|-------------------|
| Precision@5 | >0.80 | 0.60-0.80 | <0.60 |
| Recall@10 | >0.85 | 0.70-0.85 | <0.70 |
| NDCG@5 | >0.85 | 0.70-0.85 | <0.70 |
| MRR | >0.90 | 0.75-0.90 | <0.75 |

## 2. Grading Quality Evaluation

The `GradingQualityEvaluator` compares AI grades against human-graded ground truth.

### Metrics
- **MAE**: Mean Absolute Error (lower is better)
- **RMSE**: Root Mean Squared Error (penalizes large errors)
- **Accuracy**: Fraction of verdicts matching human judgment
- **Precision/Recall/F1**: Classification metrics for pass/fail decisions
- **Score Correlation**: Pearson correlation between AI and human scores

### Usage

```python
from ai.evaluation.quality_benchmarks import GradingQualityEvaluator, GradingSample

evaluator = GradingQualityEvaluator(
    grader_fn=explainable_grader.grade_coding
)

samples = [
    GradingSample(
        question={"title": "Two Sum", "description": "..."},
        code="def two_sum(nums, target): ...",
        human_score=85.0,
        human_verdict="correct",
    )
]

metrics = await evaluator.evaluate(samples)
print(GradingQualityEvaluator.print_report(metrics))
```

### Creating a Ground-Truth Dataset

```json
{
  "samples": [
    {
      "question": {
        "title": "Two Sum",
        "description": "Given an array of integers nums and an integer target...",
        "constraints": "2 <= nums.length <= 10^4",
        "sample_input": "[2,7,11,15], 9",
        "sample_output": "[0,1]"
      },
      "code": "def two_sum(nums, target):\n    seen = {}\n    for i, n in enumerate(nums):\n        complement = target - n\n        if complement in seen:\n            return [seen[complement], i]\n        seen[n] = i",
      "human_score": 95.0,
      "human_verdict": "correct"
    }
  ]
}
```

### Interpreting Results

| Metric | Excellent | Good | Needs Improvement |
|--------|-----------|------|-------------------|
| MAE | <5 points | 5-10 points | >10 points |
| RMSE | <8 points | 8-15 points | >15 points |
| Agreement | >85% | 70-85% | <70% |
| F1 Score | >0.85 | 0.70-0.85 | <0.70 |
| Correlation | >0.80 | 0.60-0.80 | <0.60 |

## 3. Hallucination Detection

The `HallucinationDetector` measures factual accuracy and identifies fabricated content.

### Metrics
- **Hallucination Rate**: Fraction of responses containing hallucinated content
- **Contradiction Rate**: Fraction of responses contradicting known facts
- **Avg Factual Accuracy**: Average accuracy score across all responses
- **Error Types**: Breakdown by contradiction, fabrication, unsupported claim, inconsistency

### Usage

```python
from ai.evaluation.quality_benchmarks import HallucinationDetector, HallucinationSample

detector = HallucinationDetector()

samples = [
    HallucinationSample(
        prompt="What is the time complexity of quicksort?",
        response="O(n log n) on average, O(n^2) worst case",
        known_facts={"quicksort_complexity": "O(n log n) average, O(n^2) worst"},
    )
]

metrics = await detector.evaluate_batch(samples)
print(HallucinationDetector.print_report(metrics))
```

### Interpreting Results

| Metric | Excellent | Acceptable | Needs Improvement |
|--------|-----------|------------|-------------------|
| Hallucination Rate | <1% | 1-5% | >5% |
| Avg Factual Accuracy | >98% | 95-98% | <95% |

## 4. Response Consistency

The `ResponseConsistencyEvaluator` measures how stable AI outputs are across repeated calls.

### Metrics
- **Score Std Dev**: Standard deviation of scores across runs (lower = more stable)
- **Verdict Consistency**: Fraction of calls returning the same verdict

### Usage

```python
from ai.evaluation.quality_benchmarks import ResponseConsistencyEvaluator

evaluator = ResponseConsistencyEvaluator(
    callable_fn=explainable_grader.grade_coding
)

metrics = await evaluator.evaluate(
    question={"title": "FizzBuzz", "description": "..."},
    code="def fizzbuzz(n): ...",
    num_calls=5,
)
print(ResponseConsistencyEvaluator.print_report(metrics))
```

### Interpreting Results

| Metric | Consistent | Borderline | Inconsistent |
|--------|-----------|------------|--------------|
| Score Std Dev | <5 | 5-10 | >10 |
| Verdict Consistency | >80% | 60-80% | <60% |

## 5. Running the Benchmark Suite

```bash
# Run all benchmarks (requires API keys)
python -m backend.benchmarks.benchmark_models

# Run RAG quality evaluation
python -m backend.benchmarks.benchmark_rag

# Run grading quality evaluation
python -m backend.benchmarks.benchmark_grading
```

## Continuous Monitoring

For production monitoring, expose metrics via:

```python
from ai.observability.metrics import metrics

# Get summary for all tasks
summary = metrics.get_llm_summary()

# Monitor cost
total_cost = metrics.counters.get("llm.total_cost", 0)
```

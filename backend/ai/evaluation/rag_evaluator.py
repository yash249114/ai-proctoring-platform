"""RAG quality evaluation — precision, recall, NDCG, MRR.

Provides offline evaluation of retrieval quality using
labeled relevance judgments (ground-truth datasets).
"""

from __future__ import annotations

import json
import logging
import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class RelevanceJudgment:
    query_id: str
    relevant_ids: List[str]
    relevance_scores: Dict[str, float]


@dataclass
class RetrievalResult:
    query_id: str
    retrieved_ids: List[str]
    scores: List[float]


@dataclass
class RetrievalMetrics:
    precision_at_k: Dict[int, float] = field(default_factory=dict)
    recall_at_k: Dict[int, float] = field(default_factory=dict)
    ndcg_at_k: Dict[int, float] = field(default_factory=dict)
    mrr: float = 0.0
    map_score: float = 0.0
    total_queries: int = 0


def precision_at_k(retrieved: List[str], relevant: List[str], k: int) -> float:
    relevant_set = set(relevant)
    top_k = retrieved[:k]
    if not top_k:
        return 0.0
    hits = sum(1 for doc in top_k if doc in relevant_set)
    return hits / len(top_k)


def recall_at_k(retrieved: List[str], relevant: List[str], k: int) -> float:
    relevant_set = set(relevant)
    top_k = retrieved[:k]
    if not relevant:
        return 0.0
    hits = sum(1 for doc in top_k if doc in relevant_set)
    return hits / len(relevant)


def dcg(relevance_scores: List[float], k: int) -> float:
    scores = relevance_scores[:k]
    if not scores:
        return 0.0
    result = scores[0]
    for i in range(1, len(scores)):
        result += scores[i] / math.log2(i + 1)
    return result


def ndcg_at_k(
    retrieved: List[str],
    relevance: Dict[str, float],
    k: int,
) -> float:
    top_k = retrieved[:k]
    if not top_k:
        return 0.0
    actual_scores = [relevance.get(doc, 0.0) for doc in top_k]
    ideal_scores = sorted(relevance.values(), reverse=True)[:k]
    actual_dcg = dcg(actual_scores, k)
    ideal_dcg = dcg(ideal_scores, k)
    if ideal_dcg == 0.0:
        return 0.0
    return actual_dcg / ideal_dcg


def reciprocal_rank(retrieved: List[str], relevant: List[str]) -> float:
    for i, doc in enumerate(retrieved, 1):
        if doc in relevant:
            return 1.0 / i
    return 0.0


def average_precision(retrieved: List[str], relevant: List[str]) -> float:
    relevant_set = set(relevant)
    if not relevant_set:
        return 0.0
    hits = 0
    sum_precisions = 0.0
    for i, doc in enumerate(retrieved, 1):
        if doc in relevant_set:
            hits += 1
            sum_precisions += hits / i
    if hits == 0:
        return 0.0
    return sum_precisions / len(relevant_set)


class RAGEvaluator:
    """Evaluate RAG retrieval quality against ground-truth judgments."""

    def __init__(self, k_values: Optional[List[int]] = None):
        self.k_values = k_values or [1, 3, 5, 10, 20]

    def evaluate(
        self,
        results: List[RetrievalResult],
        judgments: List[RelevanceJudgment],
    ) -> RetrievalMetrics:
        """Compute retrieval metrics for a set of queries."""
        judgment_map = {j.query_id: j for j in judgments}
        metrics = RetrievalMetrics(total_queries=len(results))

        all_precisions: Dict[int, List[float]] = {k: [] for k in self.k_values}
        all_recalls: Dict[int, List[float]] = {k: [] for k in self.k_values}
        all_ndcgs: Dict[int, List[float]] = {k: [] for k in self.k_values}
        mrr_values: List[float] = []
        ap_values: List[float] = []

        for result in results:
            j = judgment_map.get(result.query_id)
            if j is None:
                continue

            relevant = j.relevant_ids
            relevance = j.relevance_scores

            for k in self.k_values:
                all_precisions[k].append(
                    precision_at_k(result.retrieved_ids, relevant, k)
                )
                all_recalls[k].append(
                    recall_at_k(result.retrieved_ids, relevant, k)
                )
                all_ndcgs[k].append(
                    ndcg_at_k(result.retrieved_ids, relevance, k)
                )

            mrr_values.append(reciprocal_rank(result.retrieved_ids, relevant))
            ap_values.append(average_precision(result.retrieved_ids, relevant))

        for k in self.k_values:
            if all_precisions[k]:
                metrics.precision_at_k[k] = sum(all_precisions[k]) / len(all_precisions[k])
                metrics.recall_at_k[k] = sum(all_recalls[k]) / len(all_recalls[k])
                metrics.ndcg_at_k[k] = sum(all_ndcgs[k]) / len(all_ndcgs[k])

        if mrr_values:
            metrics.mrr = sum(mrr_values) / len(mrr_values)
        if ap_values:
            metrics.map_score = sum(ap_values) / len(ap_values)

        return metrics

    def print_report(self, metrics: RetrievalMetrics) -> str:
        lines = [
            "=" * 72,
            "RAG RETRIEVAL QUALITY REPORT",
            "=" * 72,
            f"Total queries evaluated: {metrics.total_queries}",
            "",
            "--- Precision@K ---",
        ]
        for k in self.k_values:
            if k in metrics.precision_at_k:
                lines.append(f"  P@{k:<3d}: {metrics.precision_at_k[k]:.4f}")

        lines.extend([
            "",
            "--- Recall@K ---",
        ])
        for k in self.k_values:
            if k in metrics.recall_at_k:
                lines.append(f"  R@{k:<3d}: {metrics.recall_at_k[k]:.4f}")

        lines.extend([
            "",
            "--- NDCG@K ---",
        ])
        for k in self.k_values:
            if k in metrics.ndcg_at_k:
                lines.append(f"  NDCG@{k:<3d}: {metrics.ndcg_at_k[k]:.4f}")

        lines.extend([
            "",
            "--- Composite ---",
            f"  MRR         : {metrics.mrr:.4f}",
            f"  MAP         : {metrics.map_score:.4f}",
            "=" * 72,
        ])

        return "\n".join(lines)

    @staticmethod
    def format_markdown_report(metrics: RetrievalMetrics) -> str:
        lines = [
            "## RAG Retrieval Quality Report",
            "",
            f"**Total queries evaluated:** {metrics.total_queries}",
            "",
            "| Metric | Value |",
            "|--------|-------|",
        ]
        for k in sorted(metrics.precision_at_k):
            lines.append(f"| Precision@{k} | {metrics.precision_at_k[k]:.4f} |")
        for k in sorted(metrics.recall_at_k):
            lines.append(f"| Recall@{k} | {metrics.recall_at_k[k]:.4f} |")
        for k in sorted(metrics.ndcg_at_k):
            lines.append(f"| NDCG@{k} | {metrics.ndcg_at_k[k]:.4f} |")
        lines.extend([
            f"| MRR | {metrics.mrr:.4f} |",
            f"| MAP | {metrics.map_score:.4f} |",
        ])
        return "\n".join(lines)

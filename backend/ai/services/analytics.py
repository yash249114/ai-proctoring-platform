"""AI Analytics Dashboard — aggregated metrics, trends, and cost analysis.

Provides dashboard-ready data for monitoring AI system health,
model usage, cost tracking, retrieval quality, and evaluation trends.
"""

from __future__ import annotations

import logging
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from ai.observability.metrics import metrics, LLMMetric, PipelineMetric
from ai.rag.qdrant_store import qdrant_store

logger = logging.getLogger(__name__)


class AnalyticsService:
    """Aggregates metrics for dashboard consumption.

    Provides snapshot, trend, and breakdown views of AI system
    performance, usage, and cost.

    In production, this would query Prometheus/Clickhouse instead of
    in-memory metrics.
    """

    def get_dashboard_snapshot(self) -> Dict[str, Any]:
        """Get a comprehensive dashboard snapshot."""
        llm = metrics.get_llm_summary()
        pipelines = metrics.get_pipeline_summary()
        counters = metrics.get_counters()

        return {
            "llm": {
                "total_calls": llm.get("total_calls", 0),
                "success_rate": round(llm.get("success_rate", 0) * 100, 1),
                "avg_latency_ms": round(llm.get("avg_latency_ms", 0), 1),
                "p99_latency_ms": round(llm.get("p99_latency_ms", 0), 1),
                "total_cost_usd": round(llm.get("total_cost_usd", 0), 4),
                "total_input_tokens": llm.get("total_input_tokens", 0),
                "total_output_tokens": llm.get("total_output_tokens", 0),
                "models_used": llm.get("models_used", []),
            },
            "pipelines": {
                "total_executions": pipelines.get("total_executions", 0),
                "stage_count": len(pipelines.get("stages", {})),
            },
            "counters": dict(counters),
            "rag": self._get_rag_stats(),
            "knowledge_graph": self._get_knowledge_graph_stats(),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    def get_llm_breakdown(self) -> Dict[str, Any]:
        """Break down LLM usage by model and task type."""
        by_model: Dict[str, Dict] = {}
        by_task: Dict[str, Dict] = {}

        for metric in metrics.llm_metrics:
            model = metric.model or "unknown"
            task = metric.task_type or "unknown"

            if model not in by_model:
                by_model[model] = self._empty_metric()
            if task not in by_task:
                by_task[task] = self._empty_metric()

            self._accumulate(by_model[model], metric)
            self._accumulate(by_task[task], metric)

        return {
            "by_model": self._sort_by_cost(by_model),
            "by_task": self._sort_by_cost(by_task),
        }

    def get_cost_analysis(self) -> Dict[str, Any]:
        """Get cost breakdown and projection."""
        total_cost = sum(m.cost for m in metrics.llm_metrics)
        total_calls = len(metrics.llm_metrics)
        avg_cost = total_cost / total_calls if total_calls else 0

        daily_costs: Dict[str, float] = {}
        for m in metrics.llm_metrics:
            day = m.timestamp[:10]
            daily_costs[day] = daily_costs.get(day, 0) + m.cost

        sorted_days = sorted(daily_costs.keys())
        daily_avg = sum(daily_costs.values()) / len(daily_costs) if daily_costs else 0

        return {
            "total_cost_usd": round(total_cost, 4),
            "total_calls": total_calls,
            "avg_cost_per_call_usd": round(avg_cost, 6),
            "daily_average_usd": round(daily_avg, 4),
            "projected_monthly_usd": round(daily_avg * 30, 2),
            "projected_annual_usd": round(daily_avg * 365, 2),
            "daily_costs": {d: round(c, 4) for d, c in daily_costs.items()},
            "last_updated": datetime.now(timezone.utc).isoformat(),
        }

    def get_latency_analysis(self) -> Dict[str, Any]:
        """Get latency distributions by model and task."""
        by_model: Dict[str, List[float]] = defaultdict(list)
        by_task: Dict[str, List[float]] = defaultdict(list)

        for m in metrics.llm_metrics:
            if m.latency_ms > 0:
                by_model[m.model or "unknown"].append(m.latency_ms)
                by_task[m.task_type or "unknown"].append(m.latency_ms)

        def stats(vals: List[float]) -> Dict[str, float]:
            if not vals:
                return {"avg": 0, "p50": 0, "p95": 0, "p99": 0, "min": 0, "max": 0, "count": 0}
            s = sorted(vals)
            n = len(s)
            return {
                "avg": round(sum(s) / n, 1),
                "p50": round(s[n // 2], 1),
                "p95": round(s[int(n * 0.95)], 1),
                "p99": round(s[int(n * 0.99)], 1),
                "min": round(s[0], 1),
                "max": round(s[-1], 1),
                "count": n,
            }

        return {
            "by_model": {mod: stats(lats) for mod, lats in by_model.items()},
            "by_task": {task: stats(lats) for task, lats in by_task.items()},
        }

    def get_error_analysis(self) -> Dict[str, Any]:
        """Get error rates by model and task."""
        total = len(metrics.llm_metrics)
        errors = [m for m in metrics.llm_metrics if not m.success]
        error_count = len(errors)
        error_rate = error_count / total if total else 0

        by_model: Dict[str, Dict] = {}
        by_task: Dict[str, Dict] = {}

        for m in metrics.llm_metrics:
            model = m.model or "unknown"
            task = m.task_type or "unknown"
            by_model.setdefault(model, {"total": 0, "errors": 0})
            by_task.setdefault(task, {"total": 0, "errors": 0})
            by_model[model]["total"] += 1
            by_task[task]["total"] += 1
            if not m.success:
                by_model[model]["errors"] += 1
                by_task[task]["errors"] += 1

        return {
            "total_calls": total,
            "total_errors": error_count,
            "error_rate": round(error_rate * 100, 2),
            "by_model": {
                mod: {
                    "total": d["total"],
                    "errors": d["errors"],
                    "rate": round(d["errors"] / d["total"] * 100, 2) if d["total"] else 0,
                }
                for mod, d in by_model.items()
            },
            "by_task": {
                task: {
                    "total": d["total"],
                    "errors": d["errors"],
                    "rate": round(d["errors"] / d["total"] * 100, 2) if d["total"] else 0,
                }
                for task, d in by_task.items()
            },
        }

    def get_retrieval_quality(self) -> Dict[str, Any]:
        """Get retrieval quality metrics from recent searches."""
        counters = metrics.get_counters()
        search_count = counters.get("rag.search.total", 0)

        return {
            "total_searches": search_count,
            "collections_available": list(
                qdrant_store.COLLECTIONS.keys()
            ) if hasattr(qdrant_store, "is_available") and qdrant_store.is_available else [],
        }

    def get_pipeline_health(self) -> Dict[str, Any]:
        """Get pipeline execution health metrics."""
        if not metrics.pipeline_metrics:
            return {"status": "no_data", "total_executions": 0}

        by_pipeline: Dict[str, Dict] = {}
        for pm in metrics.pipeline_metrics:
            pipeline = pm.pipeline or "default"
            by_pipeline.setdefault(pipeline, {"total": 0, "success": 0, "failures": 0, "avg_duration_ms": 0.0, "durations": []})
            by_pipeline[pipeline]["total"] += 1
            by_pipeline[pipeline]["durations"].append(pm.duration_ms)
            if pm.success:
                by_pipeline[pipeline]["success"] += 1
            else:
                by_pipeline[pipeline]["failures"] += 1

        for _, data in by_pipeline.items():
            durations = data.pop("durations")
            data["avg_duration_ms"] = round(sum(durations) / len(durations), 1) if durations else 0
            data["success_rate"] = round(data["success"] / data["total"] * 100, 1) if data["total"] else 0

        return {
            "total_executions": len(metrics.pipeline_metrics),
            "pipelines": by_pipeline,
        }

    def get_performance_summary(self) -> Dict[str, Any]:
        """Get a one-page executive performance summary."""
        snapshot = self.get_dashboard_snapshot()
        cost = self.get_cost_analysis()
        errors = self.get_error_analysis()
        latency = self.get_latency_analysis()

        llm = snapshot["llm"]

        overall_health = "healthy"
        issues = []

        if errors["error_rate"] > 5:
            overall_health = "degraded"
            issues.append(f"Error rate at {errors['error_rate']}%")

        if llm["p99_latency_ms"] > 10000:
            overall_health = "degraded" if overall_health == "healthy" else overall_health
            issues.append(f"P99 latency high ({llm['p99_latency_ms']}ms)")

        return {
            "overall_health": overall_health,
            "issues": issues,
            "llm_usage": {
                "total_calls": llm["total_calls"],
                "success_rate": llm["success_rate"],
                "avg_latency_ms": llm["avg_latency_ms"],
            },
            "cost": {
                "total_usd": cost["total_cost_usd"],
                "projected_monthly_usd": cost["projected_monthly_usd"],
            },
            "errors": {
                "rate": errors["error_rate"],
                "count": errors["total_errors"],
            },
            "timestamp": snapshot["timestamp"],
        }

    def _get_rag_stats(self) -> Dict[str, Any]:
        """Get RAG-related stats from counters."""
        counters = metrics.get_counters()
        return {
            "total_searches": counters.get("rag.search.total", 0),
            "query_expansions": counters.get("rag.query_expansion", 0),
        }

    def _get_knowledge_graph_stats(self) -> Dict[str, Any]:
        """Get knowledge graph stats from counters."""
        from ai.knowledge.knowledge_graph import knowledge_graph
        return knowledge_graph.get_stats()

    @staticmethod
    def _empty_metric() -> Dict[str, Any]:
        return {"calls": 0, "success": 0, "errors": 0, "total_cost": 0.0, "avg_latency": 0.0}

    @staticmethod
    def _accumulate(acc: Dict[str, Any], metric: LLMMetric):
        acc["calls"] += 1
        acc["success"] += 1 if metric.success else 0
        acc["errors"] += 0 if metric.success else 1
        acc["total_cost"] = round(acc["total_cost"] + metric.cost, 6)
        total_latency = acc.get("avg_latency", 0.0) * (acc["calls"] - 1) + metric.latency_ms
        acc["avg_latency"] = round(total_latency / acc["calls"], 1) if acc["calls"] else 0.0

    @staticmethod
    def _sort_by_cost(data: Dict[str, Dict]) -> List[Dict[str, Any]]:
        return sorted(
            [{"name": k, **v} for k, v in data.items()],
            key=lambda x: x["total_cost"],
            reverse=True,
        )


analytics = AnalyticsService()

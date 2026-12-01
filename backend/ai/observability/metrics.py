"""Metrics collection for AI pipeline monitoring."""

import logging
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional
from datetime import datetime, timezone
from collections import defaultdict

logger = logging.getLogger(__name__)


@dataclass
class LLMMetric:
    """Single LLM call metric."""
    model: str
    task_type: str
    input_tokens: int
    output_tokens: int
    latency_ms: float
    success: bool
    cost: float = 0.0
    error: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class PipelineMetric:
    """Pipeline execution metric."""
    pipeline: str
    stage: str
    duration_ms: float
    success: bool
    metadata: Optional[dict] = None
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class MetricsService:
    """In-memory metrics collector (swap for Prometheus in production)."""

    def __init__(self):
        self.llm_metrics: List[LLMMetric] = []
        self.pipeline_metrics: List[PipelineMetric] = []
        self.counters: Dict[str, int] = defaultdict(int)
        self.timers: Dict[str, List[float]] = defaultdict(list)

    def record_llm_call(
        self,
        model: str,
        task_type: str,
        input_tokens: int,
        output_tokens: int,
        latency_ms: float,
        success: bool,
        cost: float = 0.0,
        error: Optional[str] = None,
    ):
        """Record an LLM call."""
        metric = LLMMetric(
            model=model,
            task_type=task_type,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms,
            success=success,
            cost=cost,
            error=error,
        )
        self.llm_metrics.append(metric)
        self.counters[f"llm.{task_type}.total"] += 1
        self.counters[f"llm.total_cost"] += cost
        if success:
            self.counters[f"llm.{task_type}.success"] += 1
        else:
            self.counters[f"llm.{task_type}.error"] += 1

    def record_pipeline(self, pipeline: str, stage: str, duration_ms: float, success: bool, metadata: Optional[dict] = None):
        """Record pipeline execution."""
        metric = PipelineMetric(
            pipeline=pipeline,
            stage=stage,
            duration_ms=duration_ms,
            success=success,
            metadata=metadata,
        )
        self.pipeline_metrics.append(metric)
        key = f"pipeline.{pipeline}.{stage}"
        self.timers[key].append(duration_ms)

    def increment(self, name: str, value: int = 1):
        """Increment a counter."""
        self.counters[name] += value

    def timer(self, name: str):
        """Context manager for timing."""
        return _TimerContext(self, name)

    def get_llm_summary(self, task_type: Optional[str] = None) -> dict:
        """Get LLM metrics summary."""
        metrics = self.llm_metrics
        if task_type:
            metrics = [m for m in metrics if m.task_type == task_type]

        if not metrics:
            return {"total_calls": 0}

        latencies = [m.latency_ms for m in metrics]
        successes = sum(1 for m in metrics if m.success)

        total_cost = sum(m.cost for m in metrics)

        return {
            "total_calls": len(metrics),
            "success_rate": successes / len(metrics) if metrics else 0,
            "avg_latency_ms": sum(latencies) / len(latencies) if latencies else 0,
            "p50_latency_ms": sorted(latencies)[len(latencies) // 2] if latencies else 0,
            "p99_latency_ms": sorted(latencies)[int(len(latencies) * 0.99)] if latencies else 0,
            "total_input_tokens": sum(m.input_tokens for m in metrics),
            "total_output_tokens": sum(m.output_tokens for m in metrics),
            "total_cost_usd": round(total_cost, 6),
            "avg_cost_per_call_usd": round(total_cost / len(metrics), 8) if metrics else 0,
            "models_used": list(set(m.model for m in metrics)),
        }

    def get_pipeline_summary(self, pipeline: Optional[str] = None) -> dict:
        """Get pipeline metrics summary."""
        metrics = self.pipeline_metrics
        if pipeline:
            metrics = [m for m in metrics if m.pipeline == pipeline]

        stages = defaultdict(list)
        for m in metrics:
            stages[m.stage].append(m.duration_ms)

        return {
            "total_executions": len(metrics),
            "stages": {
                stage: {
                    "count": len(durations),
                    "avg_ms": sum(durations) / len(durations),
                    "max_ms": max(durations),
                }
                for stage, durations in stages.items()
            },
        }

    def get_counters(self) -> dict:
        """Get all counters."""
        return dict(self.counters)


class _TimerContext:
    """Context manager for timing code blocks."""

    def __init__(self, metrics: MetricsService, name: str):
        self.metrics = metrics
        self.name = name
        self.start = 0.0

    def __enter__(self):
        self.start = time.perf_counter()
        return self

    def __exit__(self, *args):
        elapsed = (time.perf_counter() - self.start) * 1000
        self.metrics.timers[self.name].append(elapsed)


# Singleton
metrics = MetricsService()

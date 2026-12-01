"""
OpenTelemetry tracing, metrics, and logging for Albus backend.

Integrates OTLP exporter for traces, Prometheus exporter for metrics,
and structured JSON logging.
"""

import os
import logging
import time
from contextlib import asynccontextmanager

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
try:
    from opentelemetry.instrumentation.motor import MotorInstrumentor
except ImportError:
    MotorInstrumentor = None

from prometheus_client import Counter, Histogram, Gauge, generate_latest
from prometheus_client.exposition import CONTENT_TYPE_LATEST

__all__ = [
    "configure_logging",
    "setup_tracing",
    "MetricsMiddleware",
    "generate_latest",
    "CONTENT_TYPE_LATEST",
    "http_requests_total",
    "http_request_duration_seconds",
    "active_users",
    "ws_messages_total",
    "evaluations_total",
    "db_operation_duration",
]

from config import LOG_LEVEL


# ── Structured JSON Logging ────────────────────────────────────────────

class JSONFormatter(logging.Formatter):
    """Output structured JSON logs for machine parsing."""

    def format(self, record):
        import json

        log = {
            "timestamp": self.formatTime(record),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info and record.exc_info[0]:
            log["exception"] = self.formatException(record.exc_info)
        return json.dumps(log)


def configure_logging():
    """Replace default logging with JSON logging."""
    handler = logging.StreamHandler()
    handler.setFormatter(JSONFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(getattr(logging, LOG_LEVEL.upper(), logging.INFO))


# ── OpenTelemetry Tracing ──────────────────────────────────────────────

def setup_tracing(app):
    """Configure OpenTelemetry tracing with OTLP export."""
    endpoint = os.getenv("OTLP_ENDPOINT", "http://localhost:4318/v1/traces")
    service_name = os.getenv("OTEL_SERVICE_NAME", "albus-backend")

    provider = TracerProvider()
    if os.getenv("ENABLE_TRACING", "false").lower() == "true":
        exporter = OTLPSpanExporter(endpoint=endpoint)
        provider.add_span_processor(BatchSpanProcessor(exporter))
    else:
        # Use a simple console exporter in dev
        from opentelemetry.sdk.trace.export import SimpleSpanProcessor
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

        provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=endpoint)))

    trace.set_tracer_provider(provider)

    # Auto-instrument FastAPI
    FastAPIInstrumentor.instrument_app(app)

    # Instrument HTTP clients
    HTTPXClientInstrumentor().instrument()

    # Instrument MongoDB
    try:
        MotorInstrumentor().instrument()
    except Exception:
        pass  # motor not always available


# ── Prometheus Metrics ─────────────────────────────────────────────────

http_requests_total = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "path", "status"],
)

http_request_duration_seconds = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10),
)

active_users = Gauge(
    "active_users",
    "Number of currently active exam sessions",
)

ws_messages_total = Counter(
    "ws_messages_total",
    "WebSocket messages",
    ["type"],
)

evaluations_total = Counter(
    "evaluations_total",
    "AI evaluations performed",
    ["type", "verdict"],
)

db_operation_duration = Histogram(
    "db_operation_duration_seconds",
    "Database operation duration in seconds",
    ["operation", "collection"],
)

# ── Middleware ──────────────────────────────────────────────────────────

class MetricsMiddleware:
    """FastAPI middleware collecting Prometheus metrics."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        import time

        method = scope.get("method", "UNKNOWN")
        path = scope.get("path", "/unknown")

        start = time.monotonic()

        async def wrapped_send(message):
            if message["type"] == "http.response.start":
                status = message.get("status", 500)
                http_requests_total.labels(method=method, path=path, status=status).inc()
                http_request_duration_seconds.labels(method=method, path=path).observe(
                    time.monotonic() - start
                )
            await send(message)

        await self.app(scope, receive, wrapped_send)




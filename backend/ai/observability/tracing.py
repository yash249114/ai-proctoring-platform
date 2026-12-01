"""Distributed tracing with OpenTelemetry and Langfuse."""

import logging
import time
from functools import wraps
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)

# OpenTelemetry imports (graceful degradation)
try:
    from opentelemetry import trace
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    OTEL_AVAILABLE = True
except ImportError:
    OTEL_AVAILABLE = False

# Langfuse imports (graceful degradation)
try:
    from langfuse import Langfuse
    from langfuse.decorators import observe, langfuse_context
    LANGFUSE_AVAILABLE = True
except ImportError:
    LANGFUSE_AVAILABLE = False

from config import (
    OTEL_EXPORTER_OTLP_ENDPOINT,
    OTEL_SERVICE_NAME,
    LANGFUSE_PUBLIC_KEY,
    LANGFUSE_SECRET_KEY,
    LANGFUSE_HOST,
)


class TracingService:
    """Unified tracing service with OpenTelemetry + Langfuse."""

    def __init__(self):
        self.tracer = None
        self.langfuse = None
        self._setup_opentelemetry()
        self._setup_langfuse()

    def _setup_opentelemetry(self):
        """Initialize OpenTelemetry tracing."""
        if not OTEL_AVAILABLE:
            logger.warning("OpenTelemetry not available — tracing disabled")
            return

        try:
            resource = Resource.create({
                "service.name": OTEL_SERVICE_NAME,
                "service.version": "2.0.0",
            })

            provider = TracerProvider(resource=resource)

            if OTEL_EXPORTER_OTLP_ENDPOINT:
                exporter = OTLPSpanExporter(
                    endpoint=OTEL_EXPORTER_OTLP_ENDPOINT,
                    insecure=True,
                )
                provider.add_span_processor(BatchSpanProcessor(exporter))

            trace.set_tracer_provider(provider)
            self.tracer = trace.get_tracer(OTEL_SERVICE_NAME)
            logger.info("OpenTelemetry tracing initialized")
        except Exception as e:
            logger.error("Failed to setup OpenTelemetry: %s", e)

    def _setup_langfuse(self):
        """Initialize Langfuse client."""
        if not LANGFUSE_AVAILABLE:
            logger.warning("Langfuse not available — LLM observability disabled")
            return

        if not LANGFUSE_PUBLIC_KEY or not LANGFUSE_SECRET_KEY:
            logger.info("Langfuse credentials not configured — skipping")
            return

        try:
            self.langfuse = Langfuse(
                public_key=LANGFUSE_PUBLIC_KEY,
                secret_key=LANGFUSE_SECRET_KEY,
                host=LANGFUSE_HOST,
            )
            logger.info("Langfuse initialized")
        except Exception as e:
            logger.error("Failed to setup Langfuse: %s", e)

    def instrument_fastapi(self, app):
        """Instrument FastAPI app with OpenTelemetry."""
        if OTEL_AVAILABLE:
            FastAPIInstrumentor.instrument_app(app)

    def start_span(self, name: str, attributes: Optional[dict] = None) -> Any:
        """Start a new tracing span."""
        if self.tracer:
            return self.tracer.start_span(name, attributes=attributes or {})
        return None

    def create_trace(self, name: str, metadata: Optional[dict] = None) -> Any:
        """Create a Langfuse trace for LLM observability."""
        if self.langfuse:
            return self.langfuse.trace(name=name, metadata=metadata or {})
        return None

    def create_generation(
        self,
        trace_obj: Any,
        name: str,
        model: str,
        input_data: Any,
        metadata: Optional[dict] = None,
    ) -> Any:
        """Create a Langfuse generation span for LLM calls."""
        if self.langfuse and trace_obj:
            return self.langfuse.generation(
                name=name,
                model=model,
                input=input_data,
                metadata=metadata or {},
                trace_id=trace_obj.id,
            )
        return None

    def flush(self):
        """Flush pending traces."""
        if self.langfuse:
            self.langfuse.flush()


def trace_llm_call(func: Callable) -> Callable:
    """Decorator to trace LLM calls with Langfuse."""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        start_time = time.time()
        result = None
        error = None

        try:
            result = await func(*args, **kwargs)
            return result
        except Exception as e:
            error = e
            raise
        finally:
            elapsed = time.time() - start_time
            logger.info(
                "LLM call %s completed in %.2fs%s",
                func.__name__,
                elapsed,
                f" (error: {error})" if error else "",
            )

    return wrapper


def trace_tool_call(func: Callable) -> Callable:
    """Decorator to trace tool/function calls."""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        start_time = time.time()
        result = None
        error = None

        try:
            result = await func(*args, **kwargs)
            return result
        except Exception as e:
            error = e
            raise
        finally:
            elapsed = time.time() - start_time
            logger.info(
                "Tool call %s completed in %.2fs%s",
                func.__name__,
                elapsed,
                f" (error: {error})" if error else "",
            )

    return wrapper


# Singleton
tracing = TracingService()

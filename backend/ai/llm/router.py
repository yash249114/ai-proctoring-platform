"""LiteLLM-based model gateway with multi-provider support.

Supports: OpenAI, Anthropic, Gemini, DeepSeek, Qwen via OpenRouter or direct.
Uses LiteLLM for provider abstraction — no vendor lock-in.

Includes built-in cost tracking and model benchmarking support.
"""

from __future__ import annotations

import json
import logging
import time
from typing import Any, Dict, List, Optional

from ai.core.config import ai_config
from ai.core.types import ModelTier, TaskType
from ai.core.utils import parse_json_response
from ai.observability.metrics import metrics
from ai.observability.tracing import tracing


# ── Cost Model (USD per 1M tokens) ──────────────────────────────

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
    """Estimate the cost of an LLM call in USD."""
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
    return round(input_cost + output_cost, 8)

logger = logging.getLogger(__name__)

try:
    import litellm
    litellm.set_verbose = False
    # Suppress noisy litellm logs
    litellm.suppress_debug_info = True
    LITELLM_AVAILABLE = True
except ImportError:
    LITELLM_AVAILABLE = False
    logger.warning("LiteLLM not installed — LLM calls will fail")


# ── Task → Tier mapping ────────────────────────────────────────────

_TASK_TIER_MAP: Dict[str, ModelTier] = {
    TaskType.EVALUATION: ModelTier.BALANCED,
    TaskType.CODE_ANALYSIS: ModelTier.CODE,
    TaskType.FEEDBACK: ModelTier.PREMIUM,
    TaskType.GRADING: ModelTier.BALANCED,
    TaskType.TUTORING: ModelTier.BALANCED,
    TaskType.INTERVIEW: ModelTier.PREMIUM,
    TaskType.QUESTION_GEN: ModelTier.BALANCED,
    TaskType.SIMPLIFICATION: ModelTier.FAST,
    TaskType.PROCTORING: ModelTier.FAST,
    TaskType.SEARCH: ModelTier.FAST,
}

# ── Fallback chain per tier ────────────────────────────────────────

_FALLBACK_CHAIN: Dict[ModelTier, List[str]] = {
    ModelTier.FAST: ["openrouter", "groq", "openai"],
    ModelTier.BALANCED: ["openrouter", "anthropic", "openai"],
    ModelTier.PREMIUM: ["openrouter", "anthropic", "openai"],
    ModelTier.CODE: ["openrouter", "openai"],
}


class LLMRouter:
    """Gateway for LLM calls with routing, fallbacks, and observability.

    Usage:
        router = LLMRouter()
        result = await router.complete(
            task=TaskType.EVALUATION,
            messages=[{"role": "user", "content": prompt}],
        )
    """

    def __init__(self):
        self._litellm = litellm if LITELLM_AVAILABLE else None

    # ── Primary API ────────────────────────────────────────────────

    async def complete(
        self,
        task: TaskType,
        messages: List[Dict[str, str]],
        *,
        tier: Optional[ModelTier] = None,
        temperature: float = 0.1,
        max_tokens: int = 1000,
        response_format: Optional[Dict[str, str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Send a chat completion request.

        Returns:
            {"content": str, "model": str, "usage": dict, "latency_ms": float}
        """
        if not LITELLM_AVAILABLE:
            raise RuntimeError("LiteLLM is not installed")

        effective_tier = tier or _TASK_TIER_MAP.get(task.value, ModelTier.BALANCED)
        providers = _FALLBACK_CHAIN.get(effective_tier, ["openrouter"])

        last_error: Optional[Exception] = None

        for provider in providers:
            model = self._resolve_model(provider, effective_tier)
            if not model:
                continue

            api_key = ai_config.get_provider_api_key(provider)
            if not api_key:
                logger.debug("No API key for %s, skipping", provider)
                continue

            start = time.perf_counter()
            try:
                kwargs: Dict[str, Any] = {
                    "model": model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    "api_key": api_key,
                }
                if provider == "openrouter":
                    kwargs["api_base"] = ai_config.providers["openrouter"].base_url
                if response_format:
                    kwargs["response_format"] = response_format

                response = await self._litellm.acompletion(**kwargs)

                elapsed_ms = (time.perf_counter() - start) * 1000
                content = response.choices[0].message.content or ""
                usage = {}
                if hasattr(response, "usage") and response.usage:
                    usage = {
                        "prompt_tokens": getattr(response.usage, "prompt_tokens", 0),
                        "completion_tokens": getattr(response.usage, "completion_tokens", 0),
                        "total_tokens": getattr(response.usage, "total_tokens", 0),
                    }

                cost = estimate_cost(
                    model,
                    usage.get("prompt_tokens", 0),
                    usage.get("completion_tokens", 0),
                )

                metrics.record_llm_call(
                    model=model,
                    task_type=task.value,
                    input_tokens=usage.get("prompt_tokens", 0),
                    output_tokens=usage.get("completion_tokens", 0),
                    latency_ms=elapsed_ms,
                    success=True,
                    cost=cost,
                )

                return {
                    "content": content,
                    "model": model,
                    "usage": usage,
                    "latency_ms": elapsed_ms,
                    "cost": cost,
                    "provider": provider,
                }

            except Exception as e:
                elapsed_ms = (time.perf_counter() - start) * 1000
                last_error = e
                logger.warning("LLM call failed on %s/%s: %s", provider, model, e)
                metrics.record_llm_call(
                    model=model,
                    task_type=task.value,
                    input_tokens=0,
                    output_tokens=0,
                    latency_ms=elapsed_ms,
                    success=False,
                    error=str(e),
                )
                continue

        raise RuntimeError(f"All providers failed. Last error: {last_error}")

    async def complete_json(
        self,
        task: TaskType,
        messages: List[Dict[str, str]],
        **kwargs,
    ) -> Dict[str, Any]:
        """Complete and parse JSON response. Returns parsed dict or error dict."""
        try:
            result = await self.complete(task, messages, **kwargs)
            parsed = parse_json_response(result["content"])
            if parsed is None:
                return {"error": "Failed to parse JSON", "raw": result["content"][:500]}
            parsed["_meta"] = {
                "model": result["model"],
                "latency_ms": result["latency_ms"],
                "usage": result["usage"],
            }
            return parsed
        except Exception as e:
            return {"error": str(e)}

    async def complete_with_prompt(
        self,
        task: TaskType,
        prompt_name: str,
        tier: Optional[ModelTier] = None,
        **template_kwargs,
    ) -> Dict[str, Any]:
        """Render a prompt template and complete.

        Convenience method that combines PromptLibrary + LLMRouter.
        """
        from ai.core.prompts import PromptLibrary

        tpl = PromptLibrary.get(prompt_name)
        if tpl is None:
            raise KeyError(f"Prompt template '{prompt_name}' not found")

        rendered = PromptLibrary.render(prompt_name, **template_kwargs)
        messages = [{"role": "user", "content": rendered}]

        return await self.complete_json(
            task=task,
            messages=messages,
            tier=tier or tpl.model_tier,
            temperature=tpl.temperature,
            max_tokens=tpl.max_tokens,
        )

    # ── Model Resolution ───────────────────────────────────────────

    def _resolve_model(self, provider: str, tier: ModelTier) -> Optional[str]:
        """Resolve provider + tier to a LiteLLM model string."""
        provider_config = ai_config.providers.get(provider)
        if not provider_config:
            return None

        model_name = provider_config.models.get(tier.value, provider_config.default_model)

        # LiteLLM format: provider/model
        if provider == "openrouter":
            return f"openrouter/{model_name}"
        elif provider == "anthropic":
            return f"anthropic/{model_name}"
        elif provider == "groq":
            return f"groq/{model_name}"
        else:
            return model_name

    # ── Introspection ──────────────────────────────────────────────

    def get_available_providers(self) -> List[Dict[str, Any]]:
        """List providers with configured API keys."""
        result = []
        for name, config in ai_config.providers.items():
            api_key = ai_config.get_provider_api_key(name)
            result.append({
                "name": name,
                "configured": bool(api_key),
                "models": config.models,
            })
        return result


# Singleton
llm_router = LLMRouter()

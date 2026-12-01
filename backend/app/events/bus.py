"""Simple in-process event bus for decoupled communication."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from typing import Any

logger = logging.getLogger(__name__)


class EventBus:
    _handlers: dict[str, list[Callable]] = {}

    @classmethod
    def on(cls, event: str) -> Callable:
        def decorator(func: Callable) -> Callable:
            if event not in cls._handlers:
                cls._handlers[event] = []
            cls._handlers[event].append(func)
            logger.debug("Registered handler %s for event %s", func.__name__, event)
            return func
        return decorator

    @classmethod
    async def emit(cls, event: str, **data: Any) -> None:
        handlers = cls._handlers.get(event, [])
        if not handlers:
            return

        logger.debug("Emitting event %s to %d handler(s)", event, len(handlers))
        results = []
        for handler in handlers:
            if asyncio.iscoroutinefunction(handler):
                result = await handler(**data)
            else:
                result = handler(**data)
            results.append(result)

    @classmethod
    def clear(cls) -> None:
        cls._handlers.clear()

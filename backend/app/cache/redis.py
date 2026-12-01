"""Redis caching layer — async with connection pooling."""

from __future__ import annotations

import json
import logging
from typing import Any, Optional

import redis.asyncio as aioredis

from app.config import settings

logger = logging.getLogger(__name__)


class RedisCache:
    _client: Optional[aioredis.Redis] = None

    @classmethod
    async def get_client(cls) -> aioredis.Redis:
        if cls._client is None:
            cls._client = aioredis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=3,
                socket_timeout=3,
            )
            logger.info("Redis cache connected: %s", settings.REDIS_URL)
        return cls._client

    @classmethod
    async def close(cls) -> None:
        if cls._client:
            await cls._client.aclose()
            cls._client = None
            logger.info("Redis cache closed")

    @classmethod
    async def get(cls, key: str) -> Any | None:
        try:
            client = await cls.get_client()
            value = await client.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.warning("Redis get failed: %s", e)
            return None

    @classmethod
    async def set(cls, key: str, value: Any, ttl: int = 300) -> bool:
        try:
            client = await cls.get_client()
            await client.setex(key, ttl, json.dumps(value, default=str))
            return True
        except Exception as e:
            logger.warning("Redis set failed: %s", e)
            return False

    @classmethod
    async def delete(cls, key: str) -> bool:
        try:
            client = await cls.get_client()
            await client.delete(key)
            return True
        except Exception as e:
            logger.warning("Redis delete failed: %s", e)
            return False

    @classmethod
    async def exists(cls, key: str) -> bool:
        try:
            client = await cls.get_client()
            return await client.exists(key) > 0
        except Exception:
            return False

    @classmethod
    async def clear_pattern(cls, pattern: str) -> None:
        try:
            client = await cls.get_client()
            keys = await client.keys(pattern)
            if keys:
                await client.delete(*keys)
        except Exception as e:
            logger.warning("Redis clear pattern failed: %s", e)

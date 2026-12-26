import json
import logging
import os
from functools import lru_cache
from typing import Any

import redis

logger = logging.getLogger(__name__)


class Cache:
    def get(self, key: str) -> dict[str, Any] | None:
        raise NotImplementedError

    def set(self, key: str, value: dict[str, Any], ttl: int = 60) -> None:
        raise NotImplementedError

    def delete(self, key: str) -> None:
        raise NotImplementedError


class NoopCache(Cache):
    def get(self, key: str) -> dict[str, Any] | None:
        return None

    def set(self, key: str, value: dict[str, Any], ttl: int = 60) -> None:
        pass

    def delete(self, key: str) -> None:
        pass


class RedisCache(Cache):
    def __init__(self, url: str):
        self._client = redis.Redis.from_url(
            url,
            decode_responses=True,
            socket_connect_timeout=0.5,
            socket_timeout=0.5,
        )

    def get(self, key: str) -> dict[str, Any] | None:
        try:
            raw = self._client.get(key)
        except redis.RedisError:
            logger.warning("Redis unavailable on get %s", key)
            return None
        return json.loads(raw) if raw else None

    def set(self, key: str, value: dict[str, Any], ttl: int = 60) -> None:
        try:
            self._client.set(key, json.dumps(value), ex=ttl)
        except redis.RedisError:
            logger.warning("Redis unavailable on set %s", key)

    def delete(self, key: str) -> None:
        try:
            self._client.delete(key)
        except redis.RedisError:
            logger.warning("Redis unavailable on delete %s", key)


@lru_cache
def get_cache() -> Cache:
    url = os.getenv("REDIS_URL")
    if url:
        return RedisCache(url)
    return NoopCache()
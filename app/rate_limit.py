import logging
import os
from functools import lru_cache

import redis
from fastapi import Depends, HTTPException, Request

logger = logging.getLogger(__name__)

WINDOW_SECONDS = 60


class RateLimiter:
    def hit(self, key: str, limit: int, window: int) -> tuple[bool, int]:
        raise NotImplementedError


class NoopRateLimiter(RateLimiter):
    def hit(self, key: str, limit: int, window: int) -> tuple[bool, int]:
        return True, 0


class RedisRateLimiter(RateLimiter):
    def __init__(self, url: str):
        self._client = redis.Redis.from_url(
            url,
            socket_connect_timeout=0.5,
            socket_timeout=0.5,
        )

    def hit(self, key: str, limit: int, window: int) -> tuple[bool, int]:
        try:
            pipe = self._client.pipeline()
            pipe.set(key, 0, ex=window, nx=True)
            pipe.incr(key)
            pipe.ttl(key)
            _, count, ttl = pipe.execute()
        except redis.RedisError:
            logger.warning("Redis unavailable, rate limiting skipped")
            return True, 0
        if count > limit:
            return False, max(int(ttl), 1)
        return True, 0


@lru_cache
def get_rate_limiter() -> RateLimiter:
    url = os.getenv("REDIS_URL")
    if url:
        return RedisRateLimiter(url)
    return NoopRateLimiter()


def rate_limit(request: Request,
               limiter: RateLimiter = Depends(get_rate_limiter)) -> None:
    limit = int(os.getenv("RATE_LIMIT_PER_MINUTE", "10"))
    client = request.client.host if request.client else "unknown"
    allowed, retry_after = limiter.hit(
        f"ratelimit:create:{client}", limit, WINDOW_SECONDS
    )
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail="Too many requests",
            headers={"Retry-After": str(retry_after)},
        )
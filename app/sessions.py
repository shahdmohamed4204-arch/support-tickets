
import logging
import os
from typing import Protocol

import redis

logger = logging.getLogger(__name__)


class SessionStoreUnavailable(Exception):
    """Raised when the session store cannot be reached."""


class SessionStore(Protocol):
    def create(self, session_id: str, user_id: str, ttl: int) -> None:
        ...

    def exists(self, session_id: str, user_id: str) -> bool:
        ...

    def delete(self, session_id: str) -> None:
        ...


class RedisSessionStore:
    def __init__(self, url: str):
        self._client = redis.Redis.from_url(
            url,
            decode_responses=True,
            socket_connect_timeout=0.5,
            socket_timeout=0.5,
        )

    def create(self, session_id: str, user_id: str, ttl: int) -> None:
        try:
            self._client.set(
                f"auth:session:{session_id}",
                user_id,
                ex=ttl,
            )
        except redis.RedisError as exc:
            raise SessionStoreUnavailable from exc

    def exists(self, session_id: str, user_id: str) -> bool:
        try:
            stored_user_id = self._client.get(
                f"auth:session:{session_id}"
            )
            return stored_user_id == user_id
        except redis.RedisError as exc:
            raise SessionStoreUnavailable from exc

    def delete(self, session_id: str) -> None:
        try:
            self._client.delete(f"auth:session:{session_id}")
        except redis.RedisError as exc:
            raise SessionStoreUnavailable from exc


class InMemorySessionStore:
    """Isolated session store for automated tests."""

    def __init__(self):
        self.sessions: dict[str, str] = {}

    def create(self, session_id: str, user_id: str, ttl: int) -> None:
        self.sessions[session_id] = user_id

    def exists(self, session_id: str, user_id: str) -> bool:
        return self.sessions.get(session_id) == user_id

    def delete(self, session_id: str) -> None:
        self.sessions.pop(session_id, None)


def get_session_store() -> SessionStore:
    url = os.getenv("REDIS_URL")

    if not url:
        raise SessionStoreUnavailable(
            "Redis session store is not configured"
        )

    return RedisSessionStore(url)

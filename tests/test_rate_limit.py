from app.main import app
from app.rate_limit import RateLimiter, RedisRateLimiter, get_rate_limiter


class FakeLimiter(RateLimiter):
    def __init__(self):
        self.counts = {}

    def hit(self, key, limit, window):
        self.counts[key] = self.counts.get(key, 0) + 1
        if self.counts[key] > limit:
            return False, 30
        return True, 0


def _payload():
    return {"title": "Charged twice", "description": "I need a refund asap"}


def test_create_ticket_is_rate_limited(client, monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "2")
    limiter = FakeLimiter()
    app.dependency_overrides[get_rate_limiter] = lambda: limiter

    assert client.post("/tickets/", json=_payload()).status_code == 201
    assert client.post("/tickets/", json=_payload()).status_code == 201
    third = client.post("/tickets/", json=_payload())

    assert third.status_code == 429
    assert third.headers["Retry-After"] == "30"


def test_reads_are_not_rate_limited(client, monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "1")
    limiter = FakeLimiter()
    app.dependency_overrides[get_rate_limiter] = lambda: limiter

    assert client.post("/tickets/", json=_payload()).status_code == 201
    for _ in range(5):
        assert client.get("/tickets/").status_code == 200


def test_rate_limiter_fails_open_when_redis_is_down():
    limiter = RedisRateLimiter("redis://127.0.0.1:1/0")
    assert limiter.hit("ratelimit:test", 1, 60) == (True, 0)
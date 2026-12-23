import pytest

from app.utils import retry


def test_retry_succeeds_after_failures():
    calls = {"n": 0}

    @retry(times=3, delay=0, exceptions=(ValueError,))
    def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise ValueError("boom")
        return "ok"

    assert flaky() == "ok"
    assert calls["n"] == 3


def test_retry_gives_up_after_all_attempts():
    calls = {"n": 0}

    @retry(times=3, delay=0, exceptions=(ValueError,))
    def always_fails():
        calls["n"] += 1
        raise ValueError("boom")

    with pytest.raises(ValueError):
        always_fails()
    assert calls["n"] == 3


def test_retry_ignores_other_exceptions():
    calls = {"n": 0}

    @retry(times=3, delay=0, exceptions=(ValueError,))
    def wrong_error():
        calls["n"] += 1
        raise KeyError("not retried")

    with pytest.raises(KeyError):
        wrong_error()
    assert calls["n"] == 1
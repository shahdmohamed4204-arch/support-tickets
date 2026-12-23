import logging
import time
from contextlib import contextmanager
from functools import wraps

logger = logging.getLogger(__name__)


def log_time(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        print(f"{func.__name__} took {time.perf_counter() - start:.4f}s")
        return result
    return wrapper


@contextmanager
def timer(label: str):
    start = time.perf_counter()
    try:
        yield
    finally:
        print(f"{label} took {time.perf_counter() - start:.4f}s")


def retry(times: int = 3, delay: float = 0.2, backoff: float = 2.0,
          exceptions: tuple[type[Exception], ...] = (Exception,)):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            wait = delay
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions:
                    if attempt == times:
                        raise
                    logger.warning(
                        "%s failed (attempt %s/%s), retrying in %.1fs",
                        func.__name__, attempt, times, wait,
                    )
                    time.sleep(wait)
                    wait *= backoff
        return wrapper
    return decorator
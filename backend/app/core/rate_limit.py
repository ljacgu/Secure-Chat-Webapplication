import time
from collections import defaultdict, deque
from dataclasses import dataclass


@dataclass
class RateLimitResult:
    allowed: bool
    remaining: int
    reset_in_seconds: int


class InMemoryRateLimiter:
    def __init__(self) -> None:
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, limit: int, window_seconds: int) -> RateLimitResult:
        now = time.time()
        bucket = self._buckets[key]

        while bucket and bucket[0] <= now - window_seconds:
            bucket.popleft()

        if len(bucket) >= limit:
            reset_in = max(1, int(window_seconds - (now - bucket[0])))
            return RateLimitResult(allowed=False, remaining=0, reset_in_seconds=reset_in)

        bucket.append(now)
        remaining = max(0, limit - len(bucket))
        return RateLimitResult(allowed=True, remaining=remaining, reset_in_seconds=window_seconds)


rate_limiter = InMemoryRateLimiter()

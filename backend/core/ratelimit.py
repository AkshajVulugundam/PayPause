"""In-memory sliding-window limiter. Suits a single-process demo only."""
import threading
import time
from collections import defaultdict, deque

from backend.core.errors import AppError


class RateLimiter:
    def __init__(self):
        self._hits: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str, limit: int, window: float = 60.0) -> None:
        now = time.monotonic()
        with self._lock:
            if len(self._hits) > 10_000:  # bound memory
                self._hits = defaultdict(deque, {
                    k: v for k, v in self._hits.items() if v and v[-1] > now - window})
            hits = self._hits[key]
            while hits and hits[0] <= now - window:
                hits.popleft()
            if len(hits) >= limit:
                wait = int(hits[0] + window - now) + 1
                raise AppError(429, "Too many requests. Please wait and try again.",
                               headers={"Retry-After": str(wait)})
            hits.append(now)

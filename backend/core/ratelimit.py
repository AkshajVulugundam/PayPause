
"""In-memory sliding-window limiter. Suits a single-process demo only."""

import math
import threading
import time
from collections import defaultdict, deque

from backend.core.errors import AppError


class RateLimiter:
    def __init__(self):
        self._hits: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str, limit: int, window: float = 60.0) -> None:
        """Allow up to 'limit' requests within the given time window."""

        if not isinstance(key, str) or not key.strip():
            raise ValueError("Rate-limit key must be a non-empty string")

        if not isinstance(limit, int) or isinstance(limit, bool) or limit <= 0:
            raise ValueError("Rate limit must be a positive integer")

        if (
            not isinstance(window, (int, float))
            or isinstance(window, bool)
            or not math.isfinite(window)
            or window <= 0
        ):
            raise ValueError("Rate-limit window must be a positive finite number")

        now = time.monotonic()

        with self._lock:

            # Periodically remove inactive keys to limit memory usage.
            if len(self._hits) > 10_000:
                self._hits = defaultdict(
                    deque,
                    {
                        k: v
                        for k, v in self._hits.items()
                        if v and v[-1] > now - window
                    },
                )

            hits = self._hits[key]

            # Remove requests outside the sliding window.
            while hits and hits[0] <= now - window:
                hits.popleft()

            # Block requests when the limit has been reached.
            if len(hits) >= limit:
                wait = max(1, math.ceil(hits[0] + window - now))

                raise AppError(
                    429,
                    "Too many requests. Please wait and try again.",
                    headers={"Retry-After": str(wait)},
                )

            # Record this permitted request.
            hits.append(now)

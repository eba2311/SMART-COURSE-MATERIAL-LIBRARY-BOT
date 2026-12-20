from collections import defaultdict
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, Request


class InMemoryRateLimiter:
    def __init__(self, limit: int, window_seconds: int = 60):
        self.limit = limit
        self.window_seconds = window_seconds
        self._hits: dict[str, list[datetime]] = defaultdict(list)

    def check(self, key: str) -> None:
        now = datetime.now(UTC)
        cutoff = now - timedelta(seconds=self.window_seconds)
        recent = [item for item in self._hits[key] if item > cutoff]
        if len(recent) >= self.limit:
            raise HTTPException(status_code=429, detail="Too many requests")
        recent.append(now)
        self._hits[key] = recent


limiter = InMemoryRateLimiter(100, 60)


async def rate_limit_middleware(request: Request, call_next):
    key = request.client.host if request.client else "unknown"
    limiter.check(key)
    return await call_next(request)

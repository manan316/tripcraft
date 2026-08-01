"""
Token-bucket rate limiter for external API calls.

These are APP-WIDE (global singleton) rate limiters — not per-user — because
the free public APIs (Nominatim, Overpass, OSRM) rate-limit by IP, meaning
all users of this app share the same budget against those services.

Nominatim: strictly 1 request/second (per their usage policy).
Overpass/OSRM: more lenient but still protective of shared public resources.
"""

import asyncio
import time
from app.core.logging import get_logger

logger = get_logger("rate_limiter")


class TokenBucketRateLimiter:
    """
    Async token-bucket rate limiter.

    - `rate`: tokens added per second
    - `bucket_size`: max tokens in bucket (burst capacity)

    Call `await limiter.acquire()` before making an external API request.
    It will block (async sleep) until a token is available.
    """

    def __init__(self, rate: float, bucket_size: int, name: str = "default"):
        self.rate = rate
        self.bucket_size = bucket_size
        self.name = name
        self.tokens = float(bucket_size)
        self.last_refill = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        """
        Acquire a single token, blocking until one is available.
        Thread-safe via asyncio.Lock.
        """
        async with self._lock:
            now = time.monotonic()
            elapsed = now - self.last_refill
            self.tokens = min(
                self.bucket_size,
                self.tokens + elapsed * self.rate,
            )
            self.last_refill = now

            if self.tokens < 1.0:
                wait_time = (1.0 - self.tokens) / self.rate
                logger.info(
                    "rate_limit_wait",
                    limiter=self.name,
                    wait_seconds=round(wait_time, 3),
                )
                await asyncio.sleep(wait_time)
                self.tokens = 0.0
                self.last_refill = time.monotonic()
            else:
                self.tokens -= 1.0


# ---------------------------------------------------------------------------
# Global singleton rate limiters — initialized at import time.
# These are shared across the entire application process.
# ---------------------------------------------------------------------------

# Import here to avoid circular imports; settings is a module-level singleton.
from app.core.config import settings  # noqa: E402

nominatim_limiter = TokenBucketRateLimiter(
    rate=settings.nominatim_rate_limit,
    bucket_size=settings.nominatim_bucket_size,
    name="nominatim",
)

overpass_limiter = TokenBucketRateLimiter(
    rate=settings.overpass_rate_limit,
    bucket_size=settings.overpass_bucket_size,
    name="overpass",
)

osrm_limiter = TokenBucketRateLimiter(
    rate=settings.osrm_rate_limit,
    bucket_size=settings.osrm_bucket_size,
    name="osrm",
)

wikipedia_limiter = TokenBucketRateLimiter(
    rate=settings.wikipedia_rate_limit,
    bucket_size=settings.wikipedia_bucket_size,
    name="wikipedia",
)

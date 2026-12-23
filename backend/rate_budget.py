"""Per-client "roadmap budget": how many roadmaps one visitor may generate per hour.

The slowapi decorators on the endpoints are a loose anti-spam cap on *requests*. This budget is what
users actually feel, and it is only spent when a roadmap is really generated, so answering the
"tell us more" dialog (which makes an extra request) does not cost the user an extra try.
"""
from fastapi import HTTPException, Request, status
from limits import parse
from limits.storage import MemoryStorage
from limits.strategies import FixedWindowRateLimiter
from slowapi.util import get_remote_address

_storage = MemoryStorage()
_strategy = FixedWindowRateLimiter(_storage)


def consume(request: Request, scope: str, limit: str, key: str | None = None) -> None:
    """Spend one unit of `limit` (for example "15/hour") or raise a readable 429."""
    item = parse(limit)
    identity = key or get_remote_address(request)
    if _strategy.hit(item, scope, identity):
        return
    reset_at = _strategy.get_window_stats(item, scope, identity).reset_time
    import time
    retry_after = max(1, int(reset_at - time.time()))
    raise HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail=f"Too many roadmaps requested ({item.amount} per {item.get_expiry() // 3600} hour). Please wait a little while and try again.",
        headers={"Retry-After": str(retry_after)},
    )


def reset() -> None:
    _storage.reset()

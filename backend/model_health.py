"""Short-lived memory of which Gemini models just failed.

Google does not expose "how much quota is left", so the only reliable signal is a failed call. We
remember a failure for a few minutes so that:
  * the model picker can show a model as "at its limit" before the user wastes a request on it, and
  * the fallback chain skips models that just failed instead of re-trying them for every request.

State is per server process (in memory). That is fine for a single free web service: after a restart
the first failed call simply re-learns it.
"""
import threading
import time

QUOTA_COOLDOWN_SECONDS = 120      # 429 / RESOURCE_EXHAUSTED
UNAVAILABLE_COOLDOWN_SECONDS = 30  # 503 / overloaded / not found

_lock = threading.Lock()
_until: dict[str, tuple[float, str]] = {}  # model -> (monotonic deadline, 'quota' | 'unavailable')


def mark_quota_exhausted(model: str) -> None:
    _mark(model, QUOTA_COOLDOWN_SECONDS, "quota")


def mark_unavailable(model: str) -> None:
    _mark(model, UNAVAILABLE_COOLDOWN_SECONDS, "unavailable")


def _mark(model: str, seconds: float, reason: str) -> None:
    with _lock:
        _until[model] = (time.monotonic() + seconds, reason)


def cooldown_reason(model: str) -> str | None:
    """'quota', 'unavailable', or None when the model is believed to be fine."""
    with _lock:
        entry = _until.get(model)
        if entry and entry[0] > time.monotonic():
            return entry[1]
        return None


def is_available(model: str) -> bool:
    return cooldown_reason(model) is None


def unavailable_models() -> set[str]:
    return {m for m in list(_until) if cooldown_reason(m)}


def reset() -> None:
    with _lock:
        _until.clear()

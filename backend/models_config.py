"""Gemini models users may pick in the UI, in fallback priority order.

The list is the single source of truth on the server:
  * only ids listed here are accepted from the client (a user-supplied model string is never passed
    straight to the API), and
  * when the chosen model is out of free quota (or unavailable), the backend moves on through the
    remaining models in this order, so a generation does not fail just because one model hit its limit.

The frontend keeps an offline copy in frontend/src/data/models.js (a unit test checks the ids match).
"""

# Order = measured speed and stability for both AI steps (see local/BLUEPRINT.md, section 1c, 2026-12-25).
MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3-flash-preview",
    "gemini-4-hydrogen",
    "gemini-helium",
    "gemini-3.6-flash",
    "gemini-3.8-flash",
    "gemini-2.5-flash-lite",  # last: Google says it is closed to new projects (404 on a new key)
]

# What the UI shows for each model. `GET /models` serves this, so a new model only needs a backend
# change; the frontend ships the same list as an offline fallback until the API answers.
MODEL_CATALOG = {
    "gemini-3.5-flash-lite": {"label": "Gemini 3.5 Flash Lite", "hint": "Fastest, light on quota", "group": "main"},
    "gemini-3.1-flash-lite": {"label": "Gemini 3.1 Flash Lite", "hint": "Fast and efficient", "group": "main"},
    "gemini-3-flash-preview": {"label": "Gemini 3 Flash", "hint": "Previous generation", "group": "more"},
    "gemini-4-hydrogen": {"label": "Gemini 4 Hydrogen", "hint": "Experimental", "group": "more"},
    "gemini-helium": {"label": "Gemini Helium", "hint": "Experimental", "group": "more"},
    "gemini-3.6-flash": {"label": "Gemini 3.6 Flash", "hint": "Balanced quality and speed", "group": "main"},
    "gemini-3.8-flash": {"label": "Gemini 3.8 Flash", "hint": "Newest, most capable", "group": "main"},
    "gemini-2.5-flash-lite": {"label": "Gemini 2.5 Flash Lite", "hint": "Oldest, most available", "group": "more"},
}

ALLOWED_MODELS = frozenset(MODELS)
DEFAULT_MODEL = MODELS[0]


def is_allowed_model(model_id: str | None) -> bool:
    return model_id is None or model_id in ALLOWED_MODELS


def build_model_chain(preferred: str | None = None) -> list[str]:
    """The picked model first, then every other model in priority order."""
    if preferred and preferred in ALLOWED_MODELS:
        return [preferred] + [m for m in MODELS if m != preferred]
    return list(MODELS)

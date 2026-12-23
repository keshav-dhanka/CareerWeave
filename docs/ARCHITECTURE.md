# Architecture

CareerWeave is a static React app, a small FastAPI service and a MySQL-compatible database, plus the Gemini API for generation.

```mermaid
flowchart LR
    U([Browser]) -->|static files| V[Vercel CDN]
    U -->|JSON over HTTPS| A[FastAPI on Render]
    A -->|SQL over TLS| D[(TiDB Cloud)]
    A -->|prompts| G{{Google Gemini}}
```

## Backend modules (`backend/`)
| Module | Responsibility |
|---|---|
| `main.py` | Routes, CORS, rate limits, the generate and clarify flow, error mapping |
| `generator.py` | Calls Gemini, retries bad JSON, `ModelSession` fallback across models |
| `models_config.py` | The allow-listed models, their order and their labels (`GET /models`) |
| `model_health.py` | Remembers models that just hit a limit, for a few minutes |
| `rate_budget.py` | Per-client "roadmaps per hour" budget, spent only when a roadmap is really generated |
| `validator.py` | Cleans AI output, finds missing details, merges the dialog's answers |
| `schemas.py` | Pydantic request and response models |
| `security.py` | JWT creation and checking, signed "clarify" tokens |
| `database_manager.py` | Pooled MySQL access, all SQL (parameterized) |
| `prompts.py` | The two system prompts (extraction and roadmap) |

## Why two AI passes
1. **Extraction** turns free text into a small structured briefing (name, background, role, skills) and suggests skills for the role.
2. **Generation** turns the briefing into the week-by-week roadmap.

Splitting them lets the app notice missing information cheaply (pass 1) and ask the user before spending the larger pass 2.

## The "tell us more" flow
```mermaid
sequenceDiagram
    actor User
    participant FE as React app
    participant API as FastAPI
    participant AI as Gemini
    User->>FE: "I want to be a content creator"
    FE->>API: POST /generate/preview
    API->>AI: pass 1: extract briefing
    AI-->>API: role found, skills missing
    API-->>FE: 422 needs_more_info + suggested skills + signed context_token
    FE->>User: dialog (pick skills, skip optional parts)
    User->>FE: answers
    FE->>API: same prompt + details + context_token
    Note over API: token replaces pass 1, no second extraction
    API->>AI: pass 2: build roadmap
    AI-->>API: roadmap JSON
    API-->>FE: 200 roadmap (+ X-Model-Used)
```

## Model selection and fallback
- The user's pick runs first. If it is **already** at its free limit when the request starts, the API answers `429` with `X-Error-Code: model_limit_reached` and nothing is generated.
- If a limit is hit **during** generation, the session moves to the next healthy model and keeps it for the rest of that request. The response header `X-Model-Used` tells the UI to show one notice at the end.
- A failed model is remembered for 2 minutes (quota) or 30 seconds (overload), so the picker can grey it out and later requests skip it.

## Rate limiting
Two layers, both per client IP (and per user id for signed-in generation):
- `slowapi` caps raw requests per hour as an anti-spam measure.
- `rate_budget` counts only real roadmaps (15 per hour for guests, 30 for users). Dialog round-trips are free.

State is in memory, so it resets when the free web service restarts. Move to Redis if abuse becomes a problem.

## Deployment
Vercel serves `frontend/` (SPA rewrite in `vercel.json`). Render runs the API from `render.yaml`. TiDB Cloud hosts the database. The frontend wakes the sleeping API in the background and shows a "connecting" step in the loading screen only if it is still starting.

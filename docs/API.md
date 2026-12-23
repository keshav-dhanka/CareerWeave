# API reference (summary)

Interactive docs are served by FastAPI at `/docs` when the server runs. Authenticated routes need `Authorization: Bearer <token>`.

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/api/health` | no | Liveness check (also used to wake the free host) |
| GET | `/models` | no | Selectable AI models and which just hit their limit |
| POST | `/signup`, `/login` | no | Create an account / get a token |
| POST | `/generate/preview` | no | Generate a roadmap without saving (guests) |
| POST | `/generate` | yes | Generate and save a roadmap |
| POST | `/roadmap/save-preview` | yes | Save a guest preview after signing up |
| GET | `/history`, `/history/summary` | yes | The user's roadmaps |
| GET/DELETE | `/roadmap/{id}` | yes | Read or delete one roadmap |
| PATCH | `/roadmap/{id}/pin`, `/roadmap/{id}/rename` | yes | Organise roadmaps |
| PATCH | `/milestone/{id}` | yes | Mark a week done or not done |
| GET/PATCH/DELETE | `/me`, `/me/profile`, `/me/password` | yes | Account management |

## Generate request
```json
{
  "user_prompt": "I want to be a content creator",
  "model": "gemini-3.5-flash-lite",
  "details": { "target_role": "...", "skills": ["Canva"], "education": "Diploma" },
  "context_token": "<from a previous needs_more_info response>"
}
```
`model`, `details` and `context_token` are optional.

## Notable responses
| Status | Meaning |
|---|---|
| 422 `{"detail": {"code": "needs_more_info", "missing": [...], "suggested_skills": [...], "context_token": "..."}}` | The prompt lacked details. Show the dialog, then re-send with `details` and `context_token`. Not an error, and not counted against the roadmap budget. |
| 429 with header `X-Error-Code: model_limit_reached` | The picked model is at its free limit; choose another. |
| 429 (other) | Too many requests or roadmaps; see `Retry-After`. |
| 503 "Every AI model has reached its free limit" | All models are exhausted right now. |
| 503 "The database is temporarily unavailable" | Database outage (not a login problem). |

Successful generation responses include `X-Model-Requested` and `X-Model-Used`; if they differ, a model switch happened mid-request.

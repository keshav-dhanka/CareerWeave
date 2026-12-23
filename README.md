<div align="center">

<img src="frontend/public/fevicon.svg" alt="CareerWeave logo" width="72" />

# CareerWeave

**Tell it where you want to go. Get a week-by-week plan to get there.**

AI-built learning roadmaps that fit *your* skills, background and goal, with clear progress tracking.

[![CI](https://github.com/keshav-dhanka/CareerWeave/actions/workflows/ci.yml/badge.svg)](https://github.com/keshav-dhanka/CareerWeave/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React_19-61DAFB?logo=react&logoColor=black)
![Gemini](https://img.shields.io/badge/Google_Gemini-8E75B2?logo=googlegemini&logoColor=white)
![TiDB](https://img.shields.io/badge/TiDB_Cloud-FF4B4B)

**[Live demo](https://career-weave.vercel.app/)** · [Architecture](docs/ARCHITECTURE.md) · [API](docs/API.md) · [Data model](docs/DATA_MODEL.md) · [Contributing](CONTRIBUTING.md)

</div>

---

## Contents

- [Overview](#overview)
- [Features](#features)
- [How it works](#how-it-works)
- [Architecture](#architecture)
- [Tech stack](#tech-stack)
- [Getting started](#getting-started)
- [Testing and quality](#testing-and-quality)
- [Project structure](#project-structure)
- [Deployment](#deployment)
- [Security](#security)
- [Roadmap](#roadmap)
- [Community](#community)
- [License](#license)

## Overview

Most people who want a new career get stuck choosing what to learn first. CareerWeave asks for your goal in plain language ("I know basic Python and want to become a data analyst") and builds a realistic, ordered plan: one milestone per week, each with a task, an estimated effort and free learning resources.

It is honest about difficulty too. If a goal is unrealistic in the time available, it says so and explains why instead of producing a fantasy plan.

## Features

| | |
|---|---|
| **Plain-language input** | Describe your goal the way you would to a friend. No forms to fill first. |
| **Smart follow-up** | If something important is missing, a short dialog offers role-specific skill suggestions you can tap. Optional parts can be skipped. |
| **Feasibility check** | Unrealistic jumps are flagged with a reason. |
| **Sequential progress** | Week N unlocks when week N-1 is done. |
| **Choose your AI model** | Pick from 8 Gemini models. If your pick is at its free limit you are told straight away; if a limit is hit mid-generation the app switches model and tells you once, at the end. |
| **Try without an account** | Guests can generate a preview and save it after signing up. |
| **Fast by design** | Example roadmaps ship with the site, pages are code-split, and the sleeping free-tier API is woken in the background. |

## How it works

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#1e1b4b','primaryTextColor':'#ffffff','primaryBorderColor':'#6366f1','lineColor':'#a5b4fc','secondaryColor':'#431407','tertiaryColor':'#0f172a','fontFamily':'Inter, sans-serif'}}}%%
flowchart LR
    A(["Your goal in plain words"]) --> B["Pass 1: understand<br/>name, background, role, skills"]
    B --> C{"Enough detail?"}
    C -- "yes" --> D["Pass 2: build the roadmap<br/>feasibility, weekly milestones, free resources"]
    C -- "no" --> E["Tell us more dialog<br/>pick skills, skip optional parts"]
    E -- "answers + signed context" --> D
    D --> F[("Saved to your account<br/>or shown as a guest preview")]

    classDef ask fill:#431407,stroke:#ff6b4a,color:#fff
    classDef ai fill:#1e1b4b,stroke:#6366f1,color:#fff
    class E ask
    class B,D ai
```

The dialog answers never go back through the AI as instructions: the first pass result is carried in a short-lived signed token, so you are not charged a second extraction.

## Architecture

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#1e1b4b','primaryTextColor':'#ffffff','primaryBorderColor':'#6366f1','lineColor':'#a5b4fc','clusterBkg':'#0f172a','clusterBorder':'#334155','fontFamily':'Inter, sans-serif'}}}%%
flowchart TB
    subgraph Client["Browser"]
        UI["React 19 + Vite<br/>code-split, bundled examples"]
    end

    subgraph Edge["Vercel"]
        CDN["Static hosting + CDN<br/>SPA rewrite, security headers"]
    end

    subgraph API["Render free web service"]
        direction TB
        R["FastAPI routes<br/>CORS, rate limits"]
        V["Validator<br/>clean, bound, merge answers"]
        G["Generator<br/>ModelSession + model health"]
        R --> V --> G
    end

    DB[("TiDB Cloud<br/>users, roadmaps, milestones")]
    LLM{{"Google Gemini<br/>8 selectable models"}}

    UI -- "static files" --> CDN
    UI -- "JSON + Bearer JWT" --> R
    R -- "pooled SQL over TLS" --> DB
    G -- "prompts" --> LLM

    classDef store fill:#052e16,stroke:#4ade80,color:#fff
    classDef ext fill:#431407,stroke:#ff6b4a,color:#fff
    class DB store
    class LLM ext
```

Deeper dive, including the request sequence, model fallback and rate limiting: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

**Model fallback at a glance**

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#1e1b4b','primaryTextColor':'#ffffff','primaryBorderColor':'#6366f1','lineColor':'#a5b4fc','fontFamily':'Inter, sans-serif'}}}%%
flowchart TD
    S(["Request starts with your picked model"]) --> Q{"Picked model at its limit?"}
    Q -- "yes, before anything ran" --> X["429: short toast<br/>Try another model"]
    Q -- "no" --> W["Generate"]
    W --> L{"Limit hit mid-way?"}
    L -- "no" --> OK(["Roadmap ready"])
    L -- "yes" --> N["Switch to next healthy model<br/>and keep it for this request"]
    N --> OK2(["Roadmap ready + one notice at the end"])

    classDef bad fill:#450a0a,stroke:#f87171,color:#fff
    classDef good fill:#052e16,stroke:#4ade80,color:#fff
    class X bad
    class OK,OK2 good
```

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React 19, Vite, React Router, GSAP, Framer Motion, React Flow |
| Backend | FastAPI, Uvicorn, Pydantic v2, SlowAPI and `limits` (rate limiting) |
| AI | Google Gemini through the `google-genai` SDK, structured JSON output |
| Database | TiDB Cloud Starter (MySQL protocol), pooled TLS connections |
| Auth and security | Bcrypt, PyJWT, strict CORS allow-list |
| Quality | `unittest`, Vitest and Testing Library, ESLint, GitHub Actions, pip-audit and npm audit |
| Hosting | Vercel (frontend), Render (API), TiDB Cloud (database) |

## Getting started

**Prerequisites:** Python 3.13, Node.js 22, a [Gemini API key](https://aistudio.google.com/), and a MySQL-compatible database (a free TiDB Cloud Starter cluster works; use a separate one for development).

```bash
git clone https://github.com/keshav-dhanka/CareerWeave.git
cd CareerWeave
```

**Backend**
```bash
python -m venv .venv
.venv\Scripts\activate            # Windows. macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env              # then fill it in (see the table below)
uvicorn backend.main:app --reload # API docs: http://127.0.0.1:8000/docs
```

**Frontend**
```bash
cd frontend
npm ci
npm run dev                       # http://localhost:5173
```

| Variable | Where | Purpose |
|---|---|---|
| `SECRET_KEY` | backend | Signs tokens. Required, 16+ characters. Generate: `python -c "import secrets; print(secrets.token_hex(32))"` |
| `GEMINI_API_KEY` | backend | Google Gemini access |
| `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `DB_SSL` | backend | Database connection (`DB_SSL=true`, port `4000` for TiDB Cloud) |
| `ALLOWED_ORIGINS` | backend | Comma-separated frontend origins allowed by CORS |
| `VITE_API_BASE_URL` | frontend | API address (default `http://localhost:8000`) |

The database schema lives in your database (TiDB SQL editor). A copy for tests is in [`tests/fixtures/schema.sql`](tests/fixtures/schema.sql); the tables are described in [docs/DATA_MODEL.md](docs/DATA_MODEL.md).

## Testing and quality

```bash
# Backend: AI and database are mocked, so this is fast and free
python -m unittest discover -s tests -t .

# Frontend
cd frontend
npm run lint      # errors fail; the warning count is capped so it can only go down
npm test
npm run build
```

**Database integration tests** run against a real MySQL and are skipped unless you opt in. They drop and recreate tables, so they only accept a database whose name starts with `test`:
```bash
TEST_DB_HOST=127.0.0.1 TEST_DB_USER=root TEST_DB_PASSWORD=secret TEST_DB_NAME=test_career_weave \
  python -m unittest tests.test_database_integration -v
```

**Continuous integration** ([`.github/workflows`](.github/workflows)) runs on every pull request: backend tests, the MySQL integration tests in a service container, frontend lint, tests and build. A separate workflow audits dependencies weekly and when they change.

## Project structure

```text
CareerWeave/
├── backend/
│   ├── main.py               # Routes, CORS, rate limits, generate and clarify flow
│   ├── generator.py          # Gemini calls, retries, ModelSession fallback
│   ├── model_health.py       # Remembers models that just hit a limit
│   ├── models_config.py      # Allow-listed models, order and labels
│   ├── rate_budget.py        # Roadmaps-per-hour budget
│   ├── validator.py          # Cleaning, missing-detail detection, merging answers
│   ├── security.py           # JWT and signed context tokens
│   ├── database_manager.py   # Pooled MySQL access layer
│   ├── prompts.py            # The two system prompts
│   └── schemas.py            # Pydantic models
├── frontend/
│   ├── src/components/       # Hero, dashboard prompt, clarify dialog, model picker, loading screen
│   ├── src/pages/            # Dashboard, roadmap view, examples, terms, privacy
│   ├── src/hooks/            # Auth, toasts, document title
│   ├── src/data/             # Bundled example roadmaps, model list
│   └── vercel.json           # SPA routing, caching, security headers
├── tests/                    # Backend unit and integration tests, schema fixture
├── docs/                     # Architecture, API, data model
├── .github/                  # CI, dependency audit, issue and PR templates
└── render.yaml               # Render blueprint for the API
```

## Deployment

Everything runs on free tiers and redeploys on every push to `main`.

| Part | Platform | Key settings |
|---|---|---|
| Frontend | Vercel | Root directory `frontend`; `VITE_API_BASE_URL` = the Render URL, no trailing slash (rebuild after changing it) |
| API | Render | Configured by `render.yaml`; secrets are set in the dashboard |
| Database | TiDB Cloud Starter | `DB_SSL=true`, port `4000` |

Render's free service sleeps when idle. The site pings it in the background and shows a "connecting" step in the loading screen only if it is still starting.

## Security

- `SECRET_KEY` is mandatory; passwords are bcrypt-hashed; login errors are generic.
- CORS allow-list, request caps and a per-client roadmap budget; input sizes are bounded; SQL is parameterized.
- The model name from the client is checked against an allow-list and never passed through blindly.
- Dialog answers are plain data merged into the briefing, not instructions to the AI.
- TLS to the database; a database outage returns 503 instead of looking like a login failure.
- Dependencies are audited in CI.

Found a vulnerability? Please follow [SECURITY.md](SECURITY.md) and report it privately.

## Roadmap

```mermaid
%%{init: {'theme':'base','themeVariables':{'cScale0':'#4F46E5','cScale1':'#ff6b4a','cScale2':'#22c55e','fontFamily':'Inter, sans-serif'}}}%%
timeline
    title CareerWeave, from prototype to platform
    section Foundations (done)
        Split deployment : Vercel, Render, TiDB Cloud
        Hardening : secrets, CORS, rate limits, input bounds
        Performance : code-split UI, bundled examples, pooled DB
    section Quality (done)
        Smarter input : tell-us-more dialog, model picker with fallback
        Engineering : CI, tests, lint gate, dependency audits, docs
    section Next
        Reliability : migrations, background generation, observability
        Product : shareable roadmaps, exports, weekly check-ins
    section Later
        Community : public roadmaps, cohorts, mentors
        Platform : more AI providers, mobile, languages
```

**Done**
- [x] Split deployment: Vercel, Render, TiDB Cloud
- [x] Security pass: required secrets, CORS allow-list, rate limits, generic login errors, input bounds
- [x] Performance pass: code-split frontend, bundled examples, pooled DB connections
- [x] "Tell us more" dialog with skippable questions and role-specific skill suggestions
- [x] Model picker with limit-aware handling, model health memory and `GET /models`
- [x] Fair rate limiting (dialog round-trips are free) and 503 for database outages
- [x] CI (unit, MySQL integration, lint, build), dependency audits, PyJWT migration
- [x] Frontend test suite, accessible dialog and toasts, Terms and Privacy pages, SEO basics
- [x] Documentation: architecture, API, data model, contributing, security policy

**Next**
- [ ] Database migrations (Alembic) and a separate development database
- [ ] Background generation with job ids and polling, so long AI calls survive refreshes
- [ ] Observability: structured logs, request ids, error tracking, uptime checks
- [ ] JWT subject becomes the immutable user id, plus token revocation
- [ ] Shared rate-limit storage (Redis) once traffic grows
- [ ] Open Graph preview image and a full accessibility audit (WCAG AA)
- [ ] End-to-end browser tests (Playwright)

**Future ideas** (open an issue to vote or propose)
- **Smarter plans:** re-plan when you fall behind, weekly check-ins and quizzes, difficulty that adapts to your pace
- **Better resources:** automatic link checking, community-rated resources, "free only" guarantee verified
- **Share and export:** public share links, PDF and calendar (ICS) export, Notion and Google Calendar sync
- **Motivation:** streaks, reminders by email, badges and shareable certificates
- **Career signals:** skill demand from job-market data, project and portfolio tracker, GitHub integration
- **More AI choice:** other providers behind one interface, bring-your-own-key
- **Reach:** more languages, light theme, installable PWA, offline reading, mobile app

## Community

CareerWeave is built in the open and gets better with more people on it. Here is where we are heading together.

**Ways to take part**
- **Use it and tell us what broke or felt confusing.** Open an [issue](https://github.com/keshav-dhanka/CareerWeave/issues/new/choose) with the bug template.
- **Pick up a task.** Look for the `good first issue` and `help wanted` labels. [CONTRIBUTING.md](CONTRIBUTING.md) gets you from clone to pull request, and CI tells you if something is off.
- **Vote on the future.** React with 👍 on issues tagged `roadmap` so the most wanted ideas go first.
- **Improve the content.** Better prompts, better example roadmaps and better docs are all welcome contributions, no deep coding needed.

**Community plans**
- [ ] Turn on GitHub Discussions for questions, ideas and show-and-tell
- [ ] Label a starter set of `good first issue` tasks
- [ ] Public roadmap board so progress is visible to everyone
- [ ] Community-curated roadmaps: publish, upvote and fork each other's plans
- [ ] Study cohorts: follow the same roadmap together, week by week
- [ ] Mentor sessions with working professionals for the roles on the site
- [ ] Contributor recognition in the README and release notes

Please keep discussions respectful and welcoming: we follow the [Contributor Covenant](https://www.contributor-covenant.org/version/2/1/code_of_conduct/).

<a href="https://github.com/keshav-dhanka/CareerWeave/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=keshav-dhanka/CareerWeave" alt="Contributors" />
</a>

## License

[MIT](LICENSE) © 2026 Keshav Dhanka

<p align="center">Built with ❤️ by <b>Keshav Dhanka</b></p>

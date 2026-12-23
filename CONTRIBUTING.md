# Contributing to CareerWeave

Thanks for helping. This guide gets you from clone to pull request.

## Ground rules
- Be kind and constructive. Assume good intent.
- Small, focused pull requests are reviewed faster than big ones.
- Never commit secrets (`.env`, API keys, database passwords). `.env` is git-ignored; `.env.example` shows the shape.

## Setup
Backend (Python 3.13):
```bash
python -m venv .venv
.venv/Scripts/activate          # Windows;  source .venv/bin/activate on macOS/Linux
pip install -r requirements.txt
cp .env.example .env            # then fill in GEMINI_API_KEY, SECRET_KEY and the DB_* values
uvicorn backend.main:app --reload
```
Frontend (Node 22):
```bash
cd frontend
npm ci
npm run dev
```
See the README for the full local-development guide.

## Before you open a pull request
Run the same checks CI runs:
```bash
python -m unittest discover -s tests -t .     # backend (AI and DB are mocked)
cd frontend && npm run lint && npm test && npm run build
```
The database integration tests (`tests/test_database_integration.py`) run only when `TEST_DB_HOST` is set. They use a throwaway MySQL database whose name starts with `test`; never point them at a real database.

## Conventions
- **Commits:** short, imperative, Conventional-Commit style (`feat: ...`, `fix: ...`, `docs: ...`, `test: ...`, `refactor: ...`).
- **Backend:** type hints, a docstring for anything non-obvious, parameterized SQL only, no `print` (use `logging`). Add or update a test for every behavior change.
- **Frontend:** function components and hooks, accessible controls (labels, keyboard, focus), no new lint errors. The lint warning count is capped; do not raise it.
- **AI changes:** prompts live in `backend/prompts.py`. Anything sent to the model from user input must be treated as data, never as instructions.
- **Docs:** update the README or `docs/` when behavior changes.

## Reporting bugs and ideas
Use the issue templates. For security problems, follow [SECURITY.md](SECURITY.md) instead of opening a public issue.

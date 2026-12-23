# Security Policy

## Reporting a vulnerability
Please do **not** open a public issue for security problems. Use GitHub's private reporting:
**Security tab > Report a vulnerability** on this repository.

Include what you found, how to reproduce it, and the impact. You will get a reply within a few days. Please give us reasonable time to fix the issue before sharing it publicly.

## Scope
The API, the web app, authentication, and how user data is stored. Out of scope: attacks that need physical access, denial-of-service by sheer volume against free hosting tiers, and issues in third-party services (Vercel, Render, TiDB Cloud, Google Gemini) themselves.

## What is already in place
Required `SECRET_KEY`, bcrypt password hashing, CORS allow-list, per-client rate limits, input length bounds, parameterized SQL, generic login errors, TLS to the database, and automated dependency audits in CI.

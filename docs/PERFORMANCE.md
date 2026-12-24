# Performance: before and after

Measured numbers for CareerWeave, kept so the README, a presentation or a project showcase can show a real before and after. "After" is filled in once the speed work (streaming, background jobs, bcrypt decision, client reuse, and so on) is done.

**How these were measured:** 2026-12-25, from one Windows laptop in India. The backend runs on Render's free tier (Singapore); the database is TiDB Cloud (Singapore). The AI is Google Gemini on the free tier, using `gemini-3.5-flash-lite` unless a row says otherwise. Each number is the median of several runs (count in the last column). Gemini speed changes with demand during the day, so treat the AI rows as typical, not guaranteed.

## Before (current code, nothing optimised yet)

| What | Before (median) | Range seen | Runs | Where measured |
|---|---|---|---|---|
| Wake-up: first request to a sleeping backend | **27.4 s** | one cold start | 1 | live site |
| Warm backend health check | **0.17 s** | 0.16 to 0.18 s | 3 | live site |
| Full roadmap, guest, end to end | **11.8 s** | 10.5 to 12.0 s | 3 | live site |
| Step 1: read and understand the prompt | **1.9 s** | 1.1 to 2.9 s | 5 | laptop to Gemini |
| Step 2: build the roadmap | **9.5 s** | 7.7 to 11.3 s | 3 | laptop to Gemini |
| Time to first token, step 1 (streaming test call) | **2.1 s** | 1.2 to 2.3 s | 3 | laptop to Gemini |
| Time to first token, step 2 (streaming test call) | **2.0 s** | 1.5 to 4.5 s | 3 | laptop to Gemini |
| Time to first token in the live app today | **not available** (no streaming: the user sees nothing until the whole roadmap is ready, about 10 to 12 s) | | | |
| Database: first connection after start | **4.7 s** | one run | 1 | laptop to TiDB |
| Database: borrow a pooled connection | **0.58 s** | 0.57 to 0.67 s | 7 | laptop to TiDB |
| Database: one query round trip | **0.19 s** | 0.19 s | 7 | laptop to TiDB |
| Password hash, bcrypt cost 12 (current default) | **0.33 s** | 0.32 to 0.33 s | 7 | laptop CPU |
| Password check, bcrypt cost 12 | **0.33 s** | 0.33 to 0.34 s | 7 | laptop CPU |
| Password hash or check, bcrypt cost 10 (for comparison) | **0.08 s** | 0.08 to 0.09 s | 7 | laptop CPU |

Notes:
- The two "time to first token" rows are measured with a streaming test call; the app does not stream yet, so they show what streaming could give, not what users get today.
- Database numbers include the network trip from the laptop to Singapore. On Render (also Singapore) they should be lower; that was not measured.
- bcrypt numbers are from a laptop CPU. Render's free instance has a much smaller CPU share, so the live cost is higher by an unmeasured factor.

## Model choice (which Gemini model is fast and steady)

Test key, both steps, no fallback, production time limits (25 s step 1, 50 s step 2). Step 1 ran 3 times and step 2 ran 2 times per model, so this is a small sample.

| Model | Step 1 ok / typical time | Step 2 ok / typical time | Verdict |
|---|---|---|---|
| gemini-3.5-flash-lite | 3 of 3, 1.6 s | 1 of 2, 10.6 s (one 503) | Fast, biggest free quota |
| gemini-3.1-flash-lite | 2 of 3, 1.1 s (one timeout) | 2 of 2, 6.0 s | Fastest roadmaps |
| gemini-3-flash-preview | 3 of 3, 3.1 s | 2 of 2, 20.0 s | Steady, slower |
| gemini-4-hydrogen | 2 of 3, 7.4 s | 2 of 2, 27.8 s | Slow, step 1 flaky |
| gemini-helium | 2 of 3, 10.1 s | 2 of 2, 27.3 s | Slow |
| gemini-3.6-flash | 2 of 3, 11.8 s | 2 of 2, 27.9 s | Slow |
| gemini-3.8-flash | 0 of 3 | 1 of 2, 48.7 s | Slowest, often too slow for the limit |
| gemini-2.5-flash-lite | not usable on the test key (Google: closed to new projects) | same | Kept last |

The model list is ordered by this table.

## After

Not measured yet. Fill this table with the same rows when the speed work is finished.

| What | Before | After | Change |
|---|---|---|---|
| Wake-up | 27.4 s | | |
| Full roadmap, end to end | 11.8 s | | |
| Time to first token in the live app | not available | | |
| Step 1 | 1.9 s | | |
| Step 2 | 9.5 s | | |
| Database borrow a pooled connection | 0.58 s | | |
| Password check (bcrypt) | 0.33 s | | |

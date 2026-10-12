# Sri Lanka A/L Commerce LMS

Implementation of the blueprint in `SL AL Commerce LMS platform.md`: FastAPI backend + Next.js frontend.

## Run locally

```bash
# backend (Python 3.11+)
cd backend
python -m venv .venv && .venv/Scripts/python -m pip install -r requirements.txt   # Windows; use .venv/bin on Linux/macOS
.venv/Scripts/python -m app.seed                 # demo curriculum + past-paper link catalog (idempotent)
.venv/Scripts/python -m uvicorn app.main:app --reload --port 8000

# frontend
cd frontend
cp .env.example .env.local
npm install && npm run dev                       # http://localhost:3000
```

Tests: `cd backend && .venv/Scripts/python -m pytest -q` (single test: `pytest tests/test_api.py::test_forum`).
Frontend checks: `npm run build` (type-checks), `npm run lint`.

Configuration is via `LMS_*` env vars (see `backend/app/config.py`): `LMS_DATABASE_URL` (SQLite by default,
PostgreSQL in production), `LMS_SECRET_KEY`, `LMS_LLM_PROVIDER` (`gemini` | `anthropic` | `none`) with the matching API key,
`LMS_OTP_DEV_MODE=false` in production.

## What is implemented (Phase 1 MVP scope)

| Blueprint feature | Status |
|---|---|
| Auth: email/password, roles, parent phone OTP | Done (OTP code is returned in dev mode; no SMS gateway wired) |
| Courses / modules / topics / lessons, en/si/ta content fields | Done (sample content only) |
| Digital Accounting Workbook (journal validation, ledger, trial balance, income statement, balance sheet, ratios) | Done, deterministic Decimal engine |
| Past-paper practice, quizzes, timed mocks, deterministic grading | Done on a small original question bank |
| Official past-paper links (govdoc.lk catalog) | Done as link-out only (see below) |
| Knowledge graph (recursive-CTE prerequisites), BKT mastery, mastery gating | Done |
| Spaced repetition (SM-2) | Done |
| Gamification: XP, levels, streak + weekly freeze, badges, peer-scoped leaderboard with private mode | Done |
| Multi-agent tutor (router, accounting/economics/business agents, assessment, synthesizer, RAG, low-confidence refusal) | Done; works offline, uses Gemini/Claude when a key is set |
| Parent weekly summary + notification outbox, teacher class view with at-risk flags | Done (outbox only; no push/SMS delivery worker) |
| Forum | Done |
| Exam-topic forecast + predicted practice questions (200 original questions) | Done, see below |
| Next.js frontend for the above | Done; `npm run build` passes |

## Not built yet (later blueprint phases or external dependencies)

Native Android/iOS, offline PWA service worker and IndexedDB sync, video hosting, Virtual Business Simulator,
Stock Market Simulator (needs CSE data), Tax calculator, economics interactive tools, handwriting recognition,
AI answer evaluation for structured questions (currently shows model answer), real embeddings + pgvector,
Redis, Alembic migrations, SMS/push delivery, xAPI/LTI, Tamil/Sinhala
content, and the real syllabus/textbook content, which needs the MoE partnership.

## Exam forecast (Phase 3 item, built early)

`backend/analysis/` holds a per-year topic table for 16 A/L papers per subject (2010-2026), read from the scanned papers.
`/api/predictions/{subject}` serves per-topic likelihoods for the next exam; the "Exam forecast" page lists them with
practice sets built from 200 original questions (60 Accounting, 70 Business Studies, 70 Economics, MCQ/numeric/short-answer/
structured). Honest limits, from backtesting on 2018-2026: topic coverage is predictable (80-87% of Paper II topics fell in
the predicted set), but the exact question slot is not (42-61%, about the same as repeating last year). Every question was
written new, not copied from papers; numeric answers were computed by script and a sample re-checked by hand, but the
set has not been reviewed by a subject teacher. `/api/syllabus/{subject}` serves the competency structure read from the
NIE teacher guides (titles and periods only; some period counts are unverified, see `notes`).

## Product decision

The platform is not monetized: no plans, payments, premium tiers or usage limits. All features are free for every user.
The blueprint's monetization sections (freemium, PayHere, carrier billing, teacher marketplace, ads, B2B licensing) are out of scope.

## Content and licensing

- Seed lessons, questions and RAG chunks are original sample text. Official NIE competency codes are not filled in.
- Past papers are **not copied**. `/api/past-papers` serves a catalog of links to govdoc.lk (checked 2026-10-12) for
  A/L Accounting, Economics and Business Studies and O/L Business & Accounting Studies, plus a link to the O/L
  English-medium textbook page. Each entry lists which media (Sinhala/Tamil/English) the paper page offers; this
  varies by year and many years are Sinhala-only. That site is a third-party aggregator whose disclaimer says
  copyright belongs to the original owners, and the blueprint advises linking rather than redistributing.
  Textbooks are not ingested into the RAG store. Turning papers into interactive scored questions needs permission
  from the Department of Examinations.

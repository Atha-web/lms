# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

AI-powered, trilingual (Sinhala/Tamil/English) LMS for Sri Lanka's A/L Commerce stream (Accounting, Business Studies, Economics, plus O/L bridge). `SL AL Commerce LMS platform.md` is the blueprint and source of truth for design decisions; `README.md` lists what is built versus not built.

Monorepo: `backend/` (FastAPI, SQLAlchemy 2, SQLite by default, PostgreSQL via `LMS_DATABASE_URL`) and `frontend/` (Next.js 16 App Router, all pages client-rendered). Note `frontend/AGENTS.md`: this Next.js version has breaking changes, so read `frontend/node_modules/next/dist/docs/` before using unfamiliar Next APIs.

## Commands

Database: `python -m scripts.db init|seed|reset --yes|stats|check|backup|schema` (see the script's docstring). `db/schema.postgresql.sql` and `db/schema.sqlite.sql` are generated DDL (`scripts.db schema`); regenerate them after changing `models.py`. There are no Alembic migrations yet.

Backend (run from `backend/`, venv at `.venv`; on Windows use `.venv/Scripts/python`):
- Install: `python -m venv .venv && .venv/Scripts/python -m pip install -r requirements.txt`
- Seed demo data (idempotent): `python -m app.seed`
- Run: `python -m uvicorn app.main:app --reload --port 8000`
- Tests: `python -m pytest -q`; single test: `python -m pytest tests/test_api.py::test_forum -q`

Frontend (run from `frontend/`): `npm run dev`, `npm run build` (also type-checks), `npm run lint`. API base URL comes from `NEXT_PUBLIC_API_URL` (default `http://localhost:8000`).

## Access control and abuse limits

`security.learner` guards every learning endpoint (courses, quizzes, workbook, cards, forum, tutor, predictions, model papers); parent accounts get 403 there and only see `/parent/children` and notifications. `app/ratelimit.py` is an in-memory brute-force guard (5 failed logins per address+e-mail, 5 wrong OTP or reset codes, 6 OTP/reset requests per 10 minutes, then 429); it is per-process, so use Redis or the database behind several workers. Password reset (`/api/auth/password-reset/*`) returns its code in the response only while `LMS_OTP_DEV_MODE=true`; there is no mail or SMS gateway yet and no e-mail verification at sign-up. Tokens live in browser storage; move to httpOnly cookies before a real deployment.

## Roles in the UI

Students see the learner menu; teachers get their own menu and a Class dashboard (`/teacher`, backed by `/api/teacher/class`, `/teacher/concept-mastery`, `/teacher/student/{id}` and `/teacher/content-analytics`, all limited to the teacher's own school); parents see `/parent`. `python -m app.seed` also creates a demo parent (phone `+94770000001`, signs in with a one-time code that the login page shows while `LMS_OTP_DEV_MODE=true`) linked to the demo student, and a demo school with a demo teacher, a demo student and six classmates with varied progress (`seed_demo_users`), which is not part of `seed()` so tests stay clean.

## Frontend language

The learner's language (`en`/`si`/`ta`) is `User.language` (set at student sign-up, changed via `PATCH /api/auth/me`). `frontend/lib/i18n.ts` holds the UI strings in all three languages; `Shell` provides `useI18n()` (`lang`, `setLang`, `t`). Every screen is translated except content that comes from the data (question and lesson text, topic and concept names, model-paper content, the tutor's starter questions); new UI text must go through `t()` and be added for all three languages (the `Record<Key, string>` tables fail the type-check otherwise). The login page uses `lib/useStoredLang.ts` for the language chosen before sign-in. The globe icon is reserved for language selection (`components/LangMenu.tsx`). Past-paper files are filtered to the learner's medium. Lessons are in all three languages: English sources in `app/data/curriculum/`, AI-written Sinhala and Tamil translations in `app/data/curriculum_i18n/<file>.<lang>.partN.json` (loaded by `curriculum.apply_translations`; validate with `python -m scripts.validate_translations`; module/topic names come from the `.names.json` files; `REVIEW.md` lists terms a native-speaking teacher must confirm). The courses API localizes names by `?lang=` and the learner's language; a missing translation falls back to English. Questions, papers and tutor notes stay English.

## Backend architecture

- `app/models.py`: the whole schema. `ProgressEvent` and `XpEvent` are append-only event logs; never update or delete them. `school_id` is the multi-tenant scope.
- `app/routers/*`: HTTP layer, `/api/...`. `auth` (JWT, roles, parent OTP), `courses` (curriculum, lesson completion, mastery), `assessments` (past papers, quizzes, mocks, grading, past-paper link catalog), `workbook`, `engagement` (stats, SM-2 cards, forum, tutor chat), `people` (parent/teacher dashboards, notification outbox, admin content tools). Role checks go through `security.require_roles`.
- `app/services/*`: domain logic, kept free of HTTP.
  - `accounting.py`: deterministic Decimal engine. Never route accounting numbers through an LLM.
  - `learning.py`: BKT, SM-2, mastery gating (3 consecutive correct), prerequisite chain via a recursive CTE (works on SQLite and PostgreSQL).
  - `gamification.py`: XP is awarded only for evidence of learning (first lesson completion, quiz score), never for time spent.
  - `rag.py`: metadata-filtered retrieval with a hashed bag-of-words embedder (offline default; swap for a multilingual embedder and pgvector in production). Requires lexical overlap so hash collisions cannot create false confidence.
  - `visuals.py`: deterministic diagram specs the tutor attaches to answers (supply/demand curves, elasticity, T-accounts with the amount from the question, SWOT, 4Ps, Porter, PESTLE, accounting equation, trial balance, accounting cycle); picked by keywords, so it works offline. The frontend draws them in `components/TutorVisual.tsx`. To add one, add a spec builder and a trigger in `pick()`.
  - `review.py`: for each wrong or unanswered non-structured question, `POST /attempts/{id}/submit` returns a `review` block (your answer, correct answer, why it is wrong, how to work it, and a similar worked example). Numeric examples come from generators that redraw until they share no figures with the question; conceptual topics use fixed scenarios matched by topic/concept keywords (`TOPIC_RULES`). Shown by `Review` in `components/QuizRunner.tsx`.
  - `tutor.py` plus `llm.py`: keyword/intent router, per-domain agents with the blueprint temperatures, a synthesizer, and a refusal when retrieval confidence is low. `llm.generate` returns `None` with no provider or on error, and callers must fall back deterministically so the app works offline.
- The platform is intentionally not monetized: no plans, payments, premium tiers or usage limits. Do not add them, and ignore the blueprint's monetization sections. Answers and explanations are stripped from questions until submission (`public_question`).
- Tests use an in-memory SQLite engine with `StaticPool` and `dependency_overrides[get_db]` (`tests/conftest.py`); every test starts from freshly seeded data.

## Question bank and notepad

Quizzes and mock exams draw on one bank of about 715 questions: 15 hand-written seed items, the 200 original forecast practice items, and the ~500 distinct multiple-choice items of the original model papers (`predictions.seed_paper_mcqs`, source `model_paper`, backfilled by `python -m app.seed`). Quizzes prefer questions the learner has not seen. Wrong answers get a review block with a try-it-yourself example (`services/review.py`). `notes` (`routers/notes.py`, `/notes` page) is a private per-learner notepad; the tutor can save an answer to it.

## Account tasks

`/tasks` (`services/tasks.py`, `routers/tasks.py`) holds large multi-part practice tasks on maintaining accounts (cash book, ledger and trial balance, petty cash, final accounts with and without adjustments, bank reconciliation, depreciation and disposal, partnership appropriation, control accounts, non-profit accounts, incomplete records). Each task is generated from a seed by plain arithmetic, so the figures are exact and "New numbers" gives a fresh variant; the server keeps the expected values and marks each table cell (`/tasks/check`), `/tasks/reveal` returns the solution and working. To add a task, write a generator that returns a `Task`, register it in `GENERATORS` and `FORECAST_TOPIC`; the test runs every generator and checks that a correct answer scores full marks.

## Forecasts

`app/data/predictions.json` (topic likelihoods) is generated by `backend/analysis/predict.py` from per-year topic tables of the past papers; `app/data/predicted_questions.json` holds original practice questions seeded as `Question(source="predicted")` and excluded from ordinary quizzes and mocks. `analysis/blueprint.py` derives each paper's structure (item counts, marks per slot, question kinds, topic mix) into `app/data/exam_blueprints.json`. Original forecast and term-exam paper sets live in `app/data/papers/*.json` (loaded by `app/exampapers.py`, served by `routers/exampapers.py` at `/api/exam-papers`, UI at `/exam-papers`); check them with `python -m scripts.validate_papers`. Paper I MCQs are auto-graded, Paper II marking schemes are revealed on request, and answers are never in the unsubmitted paper payload. Keep the forecast disclaimer in any UI that shows likelihoods: backtesting shows topic coverage is predictable but exact question slots are not.

## Content and licensing constraints

- Seed content is original sample text. Do not paste textbook or past-paper content into the repo: EPD textbooks and DoE past papers are government copyright and not freely reusable.
- Past papers, teacher guides and the O/L textbook are listed in a catalog (`app/past_papers.py`, `/api/past-papers`) built from govdoc.lk listings. At the user's request the PDFs are downloaded by `python -m scripts.download_past_papers` into `backend/storage/past_papers/` (git-ignored) and served from `/api/past-papers/files/{name}`; the catalog falls back to the source page for anything not downloaded. They are government copyright: never commit the PDFs or paste their content into the repo, and do not ingest them into RAG without permission.
- `syllabus_code` on modules is intentionally empty until curriculum experts map official NIE competency codes.

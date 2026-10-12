# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

AI-powered, trilingual (Sinhala/Tamil/English) LMS for Sri Lanka's A/L Commerce stream (Accounting, Business Studies, Economics, plus O/L bridge). `SL AL Commerce LMS platform.md` is the blueprint and source of truth for design decisions; `README.md` lists what is built versus not built.

Monorepo: `backend/` (FastAPI, SQLAlchemy 2, SQLite by default, PostgreSQL via `LMS_DATABASE_URL`) and `frontend/` (Next.js 16 App Router, all pages client-rendered). Note `frontend/AGENTS.md`: this Next.js version has breaking changes, so read `frontend/node_modules/next/dist/docs/` before using unfamiliar Next APIs.

## Commands

Backend (run from `backend/`, venv at `.venv`; on Windows use `.venv/Scripts/python`):
- Install: `python -m venv .venv && .venv/Scripts/python -m pip install -r requirements.txt`
- Seed demo data (idempotent): `python -m app.seed`
- Run: `python -m uvicorn app.main:app --reload --port 8000`
- Tests: `python -m pytest -q`; single test: `python -m pytest tests/test_api.py::test_forum -q`

Frontend (run from `frontend/`): `npm run dev`, `npm run build` (also type-checks), `npm run lint`. API base URL comes from `NEXT_PUBLIC_API_URL` (default `http://localhost:8000`).

## Backend architecture

- `app/models.py`: the whole schema. `ProgressEvent` and `XpEvent` are append-only event logs; never update or delete them. `school_id` is the multi-tenant scope.
- `app/routers/*`: HTTP layer, `/api/...`. `auth` (JWT, roles, parent OTP), `courses` (curriculum, lesson completion, mastery), `assessments` (past papers, quizzes, mocks, grading, past-paper link catalog), `workbook`, `engagement` (stats, SM-2 cards, forum, tutor chat), `people` (parent/teacher dashboards, notification outbox, admin content tools). Role checks go through `security.require_roles`.
- `app/services/*`: domain logic, kept free of HTTP.
  - `accounting.py`: deterministic Decimal engine. Never route accounting numbers through an LLM.
  - `learning.py`: BKT, SM-2, mastery gating (3 consecutive correct), prerequisite chain via a recursive CTE (works on SQLite and PostgreSQL).
  - `gamification.py`: XP is awarded only for evidence of learning (first lesson completion, quiz score), never for time spent.
  - `rag.py`: metadata-filtered retrieval with a hashed bag-of-words embedder (offline default; swap for a multilingual embedder and pgvector in production). Requires lexical overlap so hash collisions cannot create false confidence.
  - `tutor.py` plus `llm.py`: keyword/intent router, per-domain agents with the blueprint temperatures, a synthesizer, and a refusal when retrieval confidence is low. `llm.generate` returns `None` with no provider or on error, and callers must fall back deterministically so the app works offline.
- The platform is intentionally not monetized: no plans, payments, premium tiers or usage limits. Do not add them, and ignore the blueprint's monetization sections. Answers and explanations are stripped from questions until submission (`public_question`).
- Tests use an in-memory SQLite engine with `StaticPool` and `dependency_overrides[get_db]` (`tests/conftest.py`); every test starts from freshly seeded data.

## Content and licensing constraints

- Seed content is original sample text. Do not paste textbook or past-paper content into the repo: EPD textbooks and DoE past papers are government copyright and not freely reusable.
- Past papers are served as a link-out catalog (`app/past_papers.py`, `/api/past-papers`) built from govdoc.lk listings. Keep it link-only unless the user confirms permission.
- `syllabus_code` on modules is intentionally empty until curriculum experts map official NIE competency codes.

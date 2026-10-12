# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository status

Pre-implementation. The only file is `SL AL Commerce LMS platform.md`, a research and blueprint report for an AI-powered, trilingual (Sinhala/Tamil/English) LMS for Sri Lanka's A/L Commerce stream (Accounting, Business Studies, Economics; O/L bridge content). There is no source code, build system, tests, git repo or lint config yet, so there are no build or test commands. Update this file once scaffolding exists. Treat the blueprint as the source of truth for design decisions until then.

## Planned architecture (from the blueprint)

- **Modular monolith + separate AI service.** One FastAPI backend with modules for Auth/User, Content/Curriculum, Assessment, Analytics/Progress and Notifications. The AI tutoring pipeline (agents, RAG, vector store) is a separate service from day one because its scaling profile is API/GPU-bound rather than CRUD-bound.
- **Stack:** Next.js 14+ App Router PWA frontend, FastAPI, PostgreSQL 16 + pgvector, Redis, LangChain/LangGraph, Cloudflare R2, NextAuth.js with custom RBAC. LLMs are Gemini Flash for routine tutoring and Claude/GPT-4o for complex assessment grading. Payments are PayHere (including carrier billing and LankaQR) plus Stripe.
- **Multi-agent tutor (spoke-and-wheel, split by domain, not by task):**
  - Accounting agent (temp ~0.2)
  - Economics agent (~0.3)
  - Business Studies agent (~0.4)
  - Assessment agent (~0.2, kept separate from subject agents for integrity)
  - Content agent (RAG retrieval service, not an LLM)
  - Synthesizer (~0.5)
  - A lightweight routing classifier picks which agents to call.
  - Inter-agent messages are short Pydantic schemas of 3-4 fields.
- **RAG:**
  - Ingest textbooks as chapter-structured Markdown, never raw PDF text.
  - Chunk on structural boundaries, and never split a journal entry, T-account or statement.
  - Use multilingual embeddings.
  - Retrieve by filtering on subject, grade and chapter metadata first, then semantic search, then cross-encoder re-rank.
  - Chunk metadata: `subject`, `grade`, `chapter_number`, `topic`, `content_type`, `source`, `syllabus_reference` (NIE competency code).
  - When retrieval is weak, the system must admit low confidence rather than fabricate.
- **Knowledge graph:** Postgres adjacency list with recursive CTEs and JSONB (no Neo4j). Bayesian Knowledge Tracing mastery thresholds: <0.4 revisit prerequisites, 0.4–0.7 stay, >0.7 advance. Accounting uses mastery gating (e.g. 3 consecutive correct), while theory subjects use SM-2 spaced repetition.
- **Data model:** progress is event-sourced (`progress_events`, `xp_events` are immutable append-only). Multi-tenant (school) scoping must be in the schema from day one. Roles: Student, Teacher, Parent (phone OTP), Admin, School Admin.
- **Offline/low-bandwidth:** PWA with service workers, quizzes queued in IndexedDB, progress events batch-synced, WebP images under 100KB, design for 2G–3G. AI tutor calls require connectivity.
- **Standards:** xAPI event tracking and LTI provider support.

## Domain constraints to respect

- Content must be modular because the NIE syllabi (revised 2017) are due a revision. Content maps to syllabus competencies (Accounting 16, Business Studies 18, Economics 12).
- Content licensing: EPD/government textbooks are free to download but not freely reusable. OpenStax (CC BY 4.0, English only) is the only clearly legal content. Reference past papers by link rather than redistributing them. Sinhala/Tamil content depends on an MoE partnership.
- Accounting answers (ledger balances, trial balance totals, ratios) should be verified numerically and deterministically, not left to LLM judgment.
- Gamification: XP is tied to evidence of learning, not time spent. Leaderboards are peer-group scoped with an opt-out personal mode. Virtual currency never gates essential content.
- Phase 1 MVP anchors on the Digital Accounting Workbook and Past Paper Practice. The Business Simulator and Stock Market Simulator come in later phases.

# Changelog

All notable changes to **DocuMind AI** are documented in this file.

## [3.0.0] — 2026-12-30 (The Knowledge Atelier)

### Added
- **Original Visual Identity**: Light, Dark, and System themes built around *The Knowledge Atelier* design tokens, custom geometric folded-folio SVG brand mark, favicon, and social banner.
- **Public Landing Page & Demo Workspace**: Editorial landing page with interactive workflow preview and an isolated one-click sample workspace preloaded with two original PDFs.
- **Modular FastAPI Backend (`backend/app/`)**: Clean separation of core config, SQLite WAL database, auth/security, ingestion, hybrid retrieval, prompts, services, repositories, and routes.
- **Authentication & Workspace Isolation**: PBKDF2-HMAC-SHA256 account signup/login, signed hashed bearer tokens, isolated guest/demo sessions, and ownership checks across all session/document/artifact endpoints.
- **Persistent Files & Restart-Safe Indexing**: Original uploads stored on disk under `DATA_DIR/uploads/`; page texts and chunk indexes stored in SQLite (zero pickle deserialization). Legacy v2 `uploaded_docs` rows are quarantined rather than exposed.
- **Multi-Format Ingestion & Deduplication**: Supports PDF, DOCX, TXT, and Markdown with magic-byte validation, safe filename sanitization, size/page limits, and SHA-256 deduplication.
- **Hybrid Retrieval (BM25 + Semantic + RRF)**: Reciprocal Rank Fusion combining BM25 lexical precision with dense embeddings (`sentence-transformers` when installed, lightweight TF-IDF cosine fallback otherwise) and balanced multi-document allocation.
- **True Server-Sent Events (SSE) Streaming**: `/ask/stream` emits live `status`, `citations`, `token`, `done`, and `error` events with `AbortController` stop/cancel support.
- **Five Chat Modes**: Document-only, General AI (works with zero docs), Web-assisted (DuckDuckGo), Comparative analysis, and Structured research.
- **Evidence Inspector**: Resizable side drawer displaying exact filename, page number, highlighted passage text, PDF viewer toggle, and distinct web references.
- **Research Studio**: Budget-aware multi-page sampling for Executive Summary, Cross-Document Comparison, Key Findings, Contradictions, Methodology, Research Gaps, and Structured Tables.
- **Study Studio**: Flashcards (flip UI), scored MCQ practice quizzes with explanations, key definitions, and study notes with difficulty selector.
- **Artifacts & Real Exports**: Save, edit, delete, and export reports in Markdown, plain text, CSV, PDF, and OpenXML Word (`.docx`) formats preserving citations.
- **Command Palette & Accessibility**: `Ctrl/Cmd+K` palette, focus mode, mobile sidebar drawer, skip/focus-visible rings, and `prefers-reduced-motion` support.
- **Tests, Evaluation & CI**: Deterministic `pytest` suite (`backend/tests/test_backend.py`), reproducible RAG benchmark (`backend/eval/run_eval.py`), and GitHub Actions CI workflow.

### Fixed
- Migrated Groq inference to GPT-OSS 120B with a configurable 20B fallback. Chat and studio responses report the model that produced the answer.
- Added account model discovery and separate inference diagnostics. SSE forwards visible answer deltas and preserves retrieval and citation events.
- Restricted production CORS allowlist (removed wildcard `*` with credentials).
- Replaced hardcoded `--port 8000` in `Dockerfile`, `railway.toml`, and `Procfile` with dynamic `${PORT:-8000}`.
- Fixed `docker-compose.yml` browser-facing `VITE_API_URL` and switched SQLite mount to a named volume directory.
- Replaced simulated client-side typewriter streaming and fake upload progress timer with real SSE and XHR upload progress.

## [2.0.0]
- Initial FastAPI + React RAG PDF chatbot with Groq LLaMA 3.3 70B, FAISS, DuckDuckGo search, and SQLite chat history.

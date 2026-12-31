# DocuMind AI v3.0.0 — Implementation Plan

## Target Architecture & Strategy

Transform DocuMind AI from a single-file PDF chatbot into **an evidence-grounded AI workspace for intelligent document analysis, research, learning, and knowledge discovery** — tagline: **"Turn information into intelligence."**

**Selected Visual Direction: _The Knowledge Atelier_**
- Warm off-white / alabaster paper surfaces (`#FAF8F4` / `#F3F0E9`) in light mode.
- Deep graphite / charcoal studio surfaces (`#111315` / `#181B1F`) in dark mode.
- Distinctive muted mineral jade/teal accent (`#0F766E` light, `#2DD4BF` dark).
- Refined editorial + technical typography: **Instrument Serif** / **Newsreader** for display titles, **Inter** for UI & body, **JetBrains Mono** for code & citations.
- Custom geometric SVG brand mark (overlapping folded folio + prism refraction line) — no generic brain icons.

---

## Phased Delivery

### Phase 1 — Backend Foundation, Security & Persistence
Modularize `backend/main.py` into clean packages under `backend/app/`:
- `core/config.py` — Typed settings from environment, dynamic port, CORS allowlist, provider config, limits.
- `core/database.py` — SQLite WAL mode, foreign keys, schema migrations, tables for `users`, `auth_sessions`, `chat_sessions`, `chat_messages`, `documents`, `document_chunks`, `artifacts`, `study_sets`.
- `core/logging.py` — Structured logging without document text or secret leakage.
- `security/auth.py` — Password hashing (`pbkdf2_hmac` SHA-256 + random salt), signed HMAC session tokens (`HttpOnly`-friendly Bearer token), isolated guest/demo sessions, ownership enforcement.
- `security/validation.py` — Magic-byte file validation, safe filename sanitization, size/count/page limits, path traversal protection.
- `security/rate_limit.py` — Lightweight in-memory sliding-window rate limiter.
- `rag/ingestion.py` — Page-aware extraction for PDF (`pypdf`), DOCX (`python-docx` optional/stdlib XML fallback), TXT, Markdown; SHA-256 deduplication; page-preserving chunking with stable chunk IDs; real stage tracking.
- `rag/retrieval.py` — Hybrid retrieval combining BM25 keyword scoring + dense semantic vectors (configurable `sentence-transformers` / lightweight TF-IDF+SVD dense fallback so constrained hosts never crash) with Reciprocal Rank Fusion (RRF), metadata filtering, multi-document balanced allocation, deduplication.
- `rag/store.py` — **No pickle deserialization.** Persistent SQLite/JSON-backed chunk & vector store on disk (plus retained original files under `DATA_DIR/uploads/`). Survives server restarts 100% cleanly and rebuilds in-memory search indexes automatically on startup.
- `rag/prompts.py` — Strict separation of system instructions and untrusted document/web context; citation IDs (`[C1]`, `[C2]`, …); explicit insufficient-evidence instructions.
- `services/llm.py` — Configurable Groq LLM client with true streaming iterator, retries, timeouts, fallback model support, and explicit error reporting (never fakes live inference).
- `services/web_search.py` — Optional DuckDuckGo augmentation with safe timeouts.
- `services/research.py` — Budget-aware hierarchical summarization, cross-document comparison, contradiction detection, key findings, methodology extraction, research gaps, structured tables.
- `services/study.py` — Flashcards, MCQs, practice quizzes, study notes, key definitions, chapter summaries with difficulty levels.
- `services/export.py` — Real Markdown, plain text, CSV, PDF (`reportlab`), and DOCX (`python-docx`) artifact exporters preserving citations and source lists.
- `services/demo.py` — Preloaded, original sample research/engineering/business documents (real PDFs generated deterministically) for isolated recruiter-friendly demo workspaces.
- `api/routes_*.py` — Clean REST + SSE streaming endpoints with full OpenAPI docs.

### Phase 2 — Frontend Design System & Workspace
Upgrade `frontend/` preserving React 18 + Vite + Tailwind + Zustand + Framer Motion + Axios:
- Original brand assets (`frontend/public/brand/`: logo SVG, light/dark wordmarks, favicon SVG, social preview SVG).
- Design tokens (`src/index.css`, `tailwind.config.js`) for Light, Dark, and System themes.
- Full-featured views:
  - **Landing page** — Editorial hero, interactive workflow preview, real capabilities, privacy summary, CTA buttons ("Start using DocuMind", "Try sample workspace").
  - **Workspace Shell** — 3-region adaptive desktop layout: collapsible sidebar, central chat/studio area, resizable contextual Evidence Inspector.
  - **AI Chat** — True SSE streaming (`fetch` + `ReadableStream`), Stop/Abort, Retry, Regenerate, Edit & Resubmit, Copy, Export, Markdown + GFM tables + KaTeX math + syntax highlighting, chat mode selector (`Document-only`, `General AI`, `Web-assisted`, `Comparative`, `Research`), real pipeline stage indicator, clickable `[C1]` citation pills, follow-up suggestions.
  - **Document Library** — Multi-file drag-and-drop with XHR real upload progress, per-file stage status (uploading → parsing → chunking → indexing → ready), search, sort, filter, tags/collections, duplicate detection, rename, delete, retry indexing, PDF page preview.
  - **Evidence Inspector** — Flagship drawer showing exact source filename, page number, passage highlight, jump-to-page, document vs web source distinction, PDF viewer.
  - **Research Studio** — Summarization, structured analysis, multi-document comparison, key findings, contradictions, methodology, research gaps, structured extraction with clickable evidence.
  - **Study Studio** — Flashcards (flip animation), interactive MCQs & quiz scoring with explanations, study notes, key definitions, difficulty selector.
  - **Artifacts & Export** — Saved reports/notes/tables, editable content, real export to MD, TXT, CSV, PDF, DOCX.
  - **Settings** — Theme (light/dark/system), verified model selector, retrieval preferences, account/guest info, keyboard shortcuts, privacy & retention, diagnostics.
  - **Command Palette** (`Ctrl+K` / `Cmd+K`), keyboard shortcuts, focus mode, responsive mobile drawer.

### Phase 3 — Testing, Evaluation, Docs, Video & Release
- `backend/tests/` — Comprehensive `pytest` suite covering auth, isolation, upload validation, persistence/restart recovery, hybrid retrieval, citation correctness, SSE streaming, cancellation, research/study/export, rate limiting.
- `backend/eval/` — Reproducible RAG benchmark with original documents, dataset JSON, script, and measured metrics (`docs/EVALUATION_REPORT.md`).
- Frontend unit tests (`Vitest`) + build check + browser visual inspection.
- GitHub Actions workflows (`.github/workflows/ci.yml`).
- Full documentation suite + Mermaid architecture diagrams + generated PDF & DOCX Technical Project Report.
- Cinematic video production source + Playwright capture + rendered videos (checked against installed tools).
- Git push to `release/v3.0.0`, PR / tag / release, Railway & Vercel deployment verification.

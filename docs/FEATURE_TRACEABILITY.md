# DocuMind AI v3.0.0 — Feature Traceability Matrix

| ID | Feature | v2.0.0 Status | v3.0.0 Target | Verification Method |
|---|---|---|---|---|
| F01 | Original brand identity & logo/favicon | Missing (brain emoji) | The Knowledge Atelier SVG mark, wordmarks, favicon, social banner | Visual inspection & file check |
| F02 | Light, Dark, and System theme | Dark only | CSS variables + persisted preference | UI toggle & screenshot check |
| F03 | Public Landing Page | Missing | Dedicated editorial landing view + Try Sample Workspace | Browser inspection |
| F04 | Auth & isolated guest/demo workspaces | Missing | Account signup/login + signed tokens + isolated guest sessions | `pytest` cross-user isolation tests |
| F05 | Session ownership & CRUD (rename, pin, archive, delete, groups) | Partial (no auth/pin/archive) | Full CRUD with ownership checks | `pytest` + UI check |
| F06 | Persistent original files & vector index recovery | Missing (RAM dict) | Retained files on disk + SQLite/JSON persistent index (no pickle) | `pytest` restart recovery test |
| F07 | Multi-format ingestion (PDF, DOCX, TXT, MD) | PDF only | PDF, DOCX, TXT, MD + SHA-256 deduplication + validation | `pytest` ingestion suite |
| F08 | Real upload progress & stage indicators | Simulated timer | XHR upload progress + backend stage status | Code + UI check |
| F09 | Hybrid retrieval (BM25 + Dense + RRF) | FAISS only | BM25 + dense vectors + RRF + balanced multi-doc | `pytest` + eval benchmark |
| F10 | True SSE streaming & Stop/Abort | Simulated typewriter | FastAPI `StreamingResponse` SSE + `AbortController` | `pytest` + UI stream test |
| F11 | Chat modes (doc-only, general, web, compare, research) | Doc-only (400 if empty) | All 5 modes cleanly supported & labeled | `pytest` + UI check |
| F12 | Evidence Inspector & clickable citations | Basic page list | Inline `[C1]` pills + side drawer + page preview + jump-to-page | `pytest` + browser check |
| F13 | Research Studio | Missing | Hierarchical summary, compare, findings, contradictions, gaps, tables | `pytest` + UI check |
| F14 | Study Studio | Missing | Flashcards, MCQs, quiz scoring, notes, key definitions | `pytest` + UI check |
| F15 | Artifacts & Export (MD, TXT, CSV, PDF, DOCX) | Missing | Editable artifacts + real PDF/DOCX/CSV/MD/TXT downloads | `pytest` file validity checks |
| F16 | Settings & Diagnostics | Minimal | Theme, models, retrieval tuning, shortcuts, privacy, diagnostics | UI check |
| F17 | Command Palette & keyboard shortcuts | Missing | `Ctrl/Cmd+K` palette + Escape/Enter/focus shortcuts | UI check |
| F18 | Recruiter-friendly sample workspace | Missing | Preloaded original sample docs, isolated & labeled | Browser check |
| F19 | Prompt injection & security hardening | Missing | Separated system/context roles, CORS allowlist, rate limit, sanitization | `pytest` security tests |
| F20 | RAG Evaluation Benchmark | Missing | Reproducible dataset + metrics script + report | Benchmark run output |
| F21 | CI/CD & automated tests | Missing | pytest + Vitest + GitHub Actions | Test runner output |
| F22 | Comprehensive docs + PDF/DOCX technical report | Minimal README | Full `docs/` suite + Mermaid + PDF/DOCX report | File checks |
| F23 | Deployment (Railway + Vercel) | Hardcoded port 8000 | Dynamic `$PORT`, persistent `DATA_DIR`, health/readiness probes | Live URL check |

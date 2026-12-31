# DocuMind AI v3.0.0 — Project Status Log

**Last Updated:** 2026-12-30  
**Branch:** `release/v3.0.0` (backup tag `backup/pre-v3.0.0` at `e9c3f6e`)

## Completed & Verified Locally
- Modular FastAPI backend (`backend/app/`) with PBKDF2-HMAC-SHA256 auth, ownership isolation, SQLite WAL persistence (zero pickle), retained uploads, multi-format ingestion (PDF, DOCX, TXT, MD), SHA-256 deduplication, citation auditing (`audit_citations`), rate limiting, and true SSE streaming.
- *The Knowledge Atelier* React 18 frontend: Landing page, Auth modal, Command Palette (`Ctrl+K`), Chat (5 modes + stop/regenerate/edit), Document Library, resizable Evidence Inspector, Research Studio, Study Studio, Artifacts & real MD/TXT/CSV/PDF/DOCX exports, Settings & Diagnostics, mobile drawer, Light/Dark/System themes.
- Backend `pytest`: **10 passed, 0 failed**.
- Frontend `vitest`: **3 passed, 0 failed**.
- Playwright E2E + visual QA: **15/15 checks passed, 0 console errors**, 14 real screenshots saved in `docs/screenshots/`.
- Expanded 4-document / 16-query RAG benchmark comparing BM25, TF-IDF, and Hybrid RRF (`docs/EVALUATION_REPORT.md`).
- Vite production build: **passed** (5 code-split chunks).
- Rich PDF & DOCX Technical Project Reports generated with embedded real screenshots and benchmark chart.
- Both 1920×1080 30 FPS H.264 MP4 videos rendered and verified via FFmpeg 9.0.2 (`Launch_Teaser`: `50.20s`, `Product_Demonstration`: `4m 44.00s`).
- Visual QA fixes applied (`Message.jsx` code-span citation escaping, `App.jsx` demo session counts & mobile chip wrapping).

## Production recovery

The public frontend is served by Vercel and the Render Free backend is at `https://documind-ai-jr89.onrender.com`. The deployment is intended to run GPT-OSS 120B with GPT-OSS 20B as a fallback. Public release and portfolio promotion depend on verifying live document QA, citations, and SSE on the deployed commit. The local verification above records the prior release-candidate baseline.

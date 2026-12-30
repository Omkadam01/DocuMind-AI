# QA Report — DocuMind AI v3.0.0

**Date:** 2026-12-30  
**Branch:** `release/v3.0.0`

## Automated Test Results

### Backend (`py -3.13 -m pytest -v` in `backend/`)
Command exited with code `0` (**6 passed, 0 failed, 2 deprecation warnings** in 32.59s):
- `test_health_and_readiness` — PASSED
- `test_auth_and_cross_user_isolation` — PASSED (blocks unauthenticated access, blocks duplicate email, blocks cross-user session/document/page/file/delete access)
- `test_upload_validation_and_multi_format_dedup` — PASSED (rejects invalid extension & fake PDF magic bytes; ingests PDF, DOCX, MD; deduplicates identical SHA-256 PDF)
- `test_persistence_across_restart` — PASSED (fresh FastAPI app reading same `DATA_DIR` recovers docs, answers with exact page citations, and reindexes from retained file)
- `test_sse_streaming_and_general_mode` — PASSED (General AI works with zero documents; `/ask/stream` emits real `status`, `citations`, `token`, and `done` SSE events)
- `test_demo_workspace_research_study_and_exports` — PASSED (demo workspace ingests 2 original PDFs; Research compare, Study flashcards/quiz/definitions, and MD/TXT/CSV/PDF/DOCX exports return valid payloads)

### RAG Evaluation Benchmark (`py -3.13 eval/run_eval.py`)
Command exited with code `0`:
- Recall@1: `0.8333`, Recall@3: `1.0`, MRR: `0.9167`, Avg latency: `1.51 ms`.

### Frontend Production Build (`npm run build` in `frontend/`)
Command exited with code `0` (Vite 5.4.21, 1865 modules, built in 19.59s):
- `dist/index.html` — 1.21 kB (gzip 0.61 kB)
- `dist/assets/index-BHSLiJLm.css` — 29.06 kB (gzip 6.34 kB)
- `dist/assets/icons-nK8sjZsa.js` — 30.18 kB (gzip 7.32 kB)
- `dist/assets/react-DhF2dve8.js` — 133.93 kB (gzip 43.12 kB)
- `dist/assets/markdown-Cv8FojTK.js` — 169.31 kB (gzip 51.62 kB)
- `dist/assets/index-C3NTE3Yx.js` — 231.20 kB (gzip 70.05 kB)

## Defects Found & Fixed During QA
1. **Closure capture in `backend/app/api/routes.py`**: Route handlers referenced the local `llm` variable instead of `request.app.state.llm`, preventing test doubles/overrides from replacing the LLM service. Fixed and verified with `6 passed`.

## Items Not Verified in This Session
- Live Groq API inference & TTFT (requires user's `GROQ_API_KEY`).
- End-to-end Playwright browser automation across all 6 viewports and both themes (Playwright browser binaries were not preinstalled in this environment).
- Cinematic video rendering via FFmpeg (FFmpeg is not installed on PATH in this Windows environment).

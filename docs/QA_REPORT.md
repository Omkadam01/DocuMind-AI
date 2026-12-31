# QA Report — DocuMind AI v3.0.0

**Date:** 2026-12-30  
**Branch:** `release/v3.0.0`

## Release-candidate baseline

### 1. Backend (`py -3.13 -m pytest -v` in `backend/`)
Result: **10 passed, 0 failed** (2 deprecation warnings, 30.70s)
- `tests/test_backend.py`: health/readiness, auth & cross-user isolation, upload validation & multi-format SHA-256 deduplication, restart recovery, SSE streaming & general mode, demo workspace + Research/Study + MD/TXT/CSV/PDF/DOCX exports.
- `tests/test_extended.py`: session switching/pin/archive & document deletion, concurrent requests & citation refs, provider 503 failure & 429 rate limiting, logout token revocation & artifact edit/export.

### 2. Frontend Unit Tests (`npm test` in `frontend/`)
Result: **3 passed, 0 failed** (Vitest 2.1.9 + React Testing Library)
- `BrandLogo` rendering, `LandingPage` CTA + theme toggle, `Message` inline citation pill opens `EvidenceInspector`.

### 3. Browser E2E & Visual QA (`scripts/capture_screenshots_and_e2e.py`)
Result: **15 passed, 15 total, 0 console errors** (`docs/screenshots/e2e_report.json`)
- Desktop `1440×900` Light & Dark modes (Landing, Sample Workspace, Evidence Inspector, Library, Research Studio, Study Studio, Artifacts, Settings, Command Palette `Ctrl+K`)
- Tablet `768×1024` (zero horizontal overflow)
- Mobile `390×844` Landing & Workspace (zero horizontal overflow, drawer starts closed)

### 4. Production Build (`npm run build` in `frontend/`)
Result: **Passed** (Vite 5.4.21, 1865 modules, 5 code-split chunks; `index.js` 231.35 kB / 70.12 kB gzip)

### 5. Expanded RAG Benchmark (`backend/eval/run_benchmark_v2.py`)
Result: **Passed** (4 original PDFs, 13 chunks, 16 queries incl. cross-doc & unanswerable; `docs/EVALUATION_REPORT.md`):
- BM25: R@1 `0.9231`, R@3 `0.9231`, MRR `0.9423`, avg `1.49 ms`, unanswerable rejection `100%`
- TF-IDF: R@1 `0.8462`, R@3 `0.9231`, MRR `0.9038`, avg `2.12 ms`, unanswerable rejection `100%`
- Hybrid RRF: R@1 `0.8462`, R@3 `0.9231`, MRR `0.9038`, avg `5.38 ms`, unanswerable rejection `100%`

### 6. Media & Technical Report Deliverables
- `docs/DocuMind_AI_v3.0_Technical_Report.pdf` (`762,561` bytes — real embedded screenshots & benchmark chart)
- `docs/DocuMind_AI_v3.0_Technical_Report.docx` (`699,359` bytes — editable Word report with embedded screenshots & chart)
- `video/DocuMind_AI_v3.0_Launch_Teaser.mp4` (`982,696` bytes — `1920x1080`, `30 fps`, H.264, `00:00:50.20`, embedded `mov_text` captions)
- `video/DocuMind_AI_v3.0_Product_Demonstration.mp4` (`3,432,268` bytes — `1920x1080`, `30 fps`, H.264, `00:04:44.00`, embedded `mov_text` captions)

## Real UI Defects Found & Fixed During Visual QA
1. Inline backticked code spans like `` `[C1]` `` were erroneously rewritten as `[C1](#cite-C1)`. Fixed in `frontend/src/components/Message.jsx`.
2. Demo workspace sidebar showed `0 docs · 0 msgs` immediately after creation. Fixed in `frontend/src/App.jsx` by refreshing `listSessions()`.
3. Mobile top-bar `"2 sources"` chip wrapped onto two lines at `390px`. Fixed with `whitespace-nowrap flex-shrink-0` in `frontend/src/App.jsx`.

## GPT-OSS migration

The expanded retrieval benchmark was rerun with the original four documents and 16 queries. Recall and MRR matched the baseline. This benchmark measures retrieval independently of answer generation. Live checks need to cover GPT-OSS answers, citation correctness, streaming, and both studios.

The migration backend suite passed 19 tests under Python 3.13, including mocked Groq SDK requests and streams, fallback attribution, credential redaction, and obsolete model IDs. The frontend build passed. Mocked provider tests do not verify availability for the deployed Groq account.

Production API verification on merge commit `5e85555` confirmed both models with real Groq responses. The checks covered health and CORS, guest and demo authentication, four file formats, document-grounded REST, general mode, multi-document comparison, Research and Study Studios, artifact editing, four export formats, and isolation between independent guest users. Render reported approximately 76 MiB of memory in sampled production metrics against its 512 MiB limit.

The live stream emitted multiple visible token events and a correct document answer in a test workspace. GPT-OSS used corner brackets around the inline citation ID. The final compatibility fix recognizes both citation formats and tests their links in the browser.

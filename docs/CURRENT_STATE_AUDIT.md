# DocuMind AI — Current State Audit (v2.0.0 Baseline)

**Audit Date:** 2026-12-30  
**Repository:** `https://github.com/Omkadam01/DocuMind-AI`  
**Baseline Commit SHA:** `e9c3f6ead2827d194087310233407e7bcb355c65`  
**Backup Reference:** Git tag `backup/pre-v3.0.0`  
**Target Release Branch:** `release/v3.0.0`  
**Existing Railway Service:** `DocuMind-AI` (`546e0f16-2508-46cf-8960-62dde44b2df1`, domain `https://documind-ai-production-6786.up.railway.app`, latest deployment `27b16a0d-b2e2-4536-9363-d523edfbcae2` status `REMOVED`)  
**Existing Vercel Project:** Not visible under the currently connected Vercel team (`Innovexxa` / `team_BsVu7ZomwR4NdhHiqFcfdlLn`); requires verification before production promotion.

---

## 1. Repository Inventory

| Area | Files | Notes |
|---|---|---|
| Backend | `backend/main.py` (459 lines), `backend/requirements.txt`, `backend/Dockerfile`, `backend/Procfile`, `backend/railway.toml`, `backend/.env.example` | Single-file FastAPI application containing DB setup, helpers, RAG logic, and routes |
| Frontend | `frontend/src/App.jsx`, `index.css`, `main.jsx`, `components/{Sidebar,ChatArea,Message,WelcomeScreen}.jsx`, `lib/{api,store}.js`, `index.html`, `package.json`, `vite.config.js`, `tailwind.config.js`, `vercel.json`, `.env.example` | React 18 + Vite 5 + Tailwind 3 + Zustand + Framer Motion + Axios |
| Deployment | `docker-compose.yml`, `README.md`, `.gitignore` | No CI/CD workflows, no test suite, no `docs/` directory |

Git history (4 commits on `main`):
- `e9c3f6e` `railway.toml`
- `ab7f1ec` `railway.toml`
- `55a269a` `README.md`
- `7bd3b98` `Initial production release - DocuMind AI`

---

## 2. Verified Deficiencies

Every deficiency below was confirmed directly in the source files:

### Security & Isolation (Critical)
1. **No authentication or ownership enforcement** — `backend/main.py` exposes all endpoints (`/sessions`, `/sessions/{id}/*`, `/ask`) without authentication tokens, user accounts, or session ownership checks. Any caller can list, read, rename, upload to, or delete any session.
2. **Unrestricted CORS with credentials** — `allow_origins=["*"]` combined with `allow_credentials=True` in `backend/main.py` lines 38–44.
3. **No upload validation or filename sanitization** — `upload_documents()` accepts arbitrary files with no MIME/magic-byte check, no size/count limit, no page limit, and uses raw `f.filename` directly as dictionary key and metadata.
4. **No prompt-injection boundaries** — Retrieved document text and web search snippets are interpolated directly into a single `user` prompt (`backend/main.py` lines 397–424) without separating system instructions from untrusted content.
5. **No rate limiting or security headers** — Endpoints have no per-user or per-IP throttling.

### Persistence & Data Integrity (Critical)
6. **In-memory FAISS vector store** — `SESSIONS: dict = {}` in `backend/main.py` holds all vector stores, metadata, summaries, and page texts in RAM. Every backend restart wipes all indexes and extracted text.
7. **Original uploaded files not retained** — `UPLOAD_DIR = Path("uploads")` is created at line 47 but never written to. Uploaded PDF bytes are discarded after extraction.
8. **Metadata/index divergence after restart** — `uploaded_docs` rows survive in SQLite (`documind.db`) while `SESSIONS[session_id]["vector_store"]` vanishes, leaving users seeing listed documents that fail to answer questions.
9. **Filename-based document identity** — Documents are keyed by `f.filename` rather than immutable IDs or content hashes; uploading two files with the same name collides silently and overwrites metadata/page texts.
10. **No document delete or reindex endpoint** — Users cannot delete an individual document or rebuild its index without deleting the entire session.

### RAG & AI Quality (High)
11. **Simulated streaming** — `ChatArea.jsx` calls blocking `POST /ask` and runs a `requestAnimationFrame` typewriter loop (`chunkSize = 8`) after the full answer has already arrived.
12. **Simulated upload progress** — `Sidebar.jsx` runs `setInterval(() => setUploadProgress(p => Math.min(p + 8, 85)), 200)` instead of measuring real upload/processing stages.
13. **Fragile text-matching page references** — `find_page_references()` searches only `chunk_text[:80].lower()` inside `page_text.lower()` instead of preserving page numbers during extraction and chunking.
14. **Chunk size misdocumented** — README describes `350 tokens, 15% overlap`, whereas `RecursiveCharacterTextSplitter(chunk_size=350, chunk_overlap=55)` splits by characters, not tokens.
15. **Truncated document-level summaries** — `pdf_summaries[f.filename] = full_text[:8000]`, and `/ask` truncates again to `summary[:5000]`, dropping the rest of any large document.
16. **General chat advertised but rejected** — `ChatArea.jsx` prompts users to *"Ask a question or upload PDFs to get started…"*, yet `POST /ask` raises HTTP 400 if `vector_store` is empty.
17. **Arbitrary relevance display** — `ask_question()` computes `round((1 - min(score, 2) / 2) * 100, 1)` from raw L2 distance and labels it `Relevance` in the prompt context.
18. **No semantic + keyword hybrid retrieval** — Retrieval relies solely on dense FAISS similarity search; exact terms, acronyms, and identifiers are easily missed.
19. **Eager global model initialization** — `Groq(api_key=os.getenv("GROQ_API_KEY"))` and `HuggingFaceEmbeddings(...)` run at module import time, causing startup failure if `GROQ_API_KEY` is missing and slow cold starts with no readiness probe.
20. **Unused `sqlite3` connection handling** — `list_sessions()` opens a second SQLite connection per session (N+1 query pattern), and `SQLite` has no WAL mode or foreign key enforcement (`PRAGMA foreign_keys = ON`).

### Frontend, UX & Accessibility (Medium–High)
21. **Single theme only (dark neon/glass)** — Generic dark blue/purple glassmorphism with emoji brain favicon (`🧠`) and `Brain` Lucide icon as brand mark.
22. **No landing page, evidence inspector, PDF viewer, Research Studio, Study Studio, Artifacts, or Command Palette**.
23. **Incomplete error handling & cancellation** — `api.js` shows global toasts even for background polling/silent checks; no abort/stop generation, retry, regenerate, edit-and-resubmit, or React error boundary.
24. **Missing automated tests and CI** — Zero unit, integration, or E2E tests and no `.github/workflows/`.
25. **Missing accessibility features** — No skip links, reduced-motion handling, focus rings for light/dark themes, or screen-reader labels on icon-only buttons.

### Deployment Portability (High)
26. **Hardcoded port in `railway.toml` and `Dockerfile`** — Both bind `--port 8000` instead of reading `$PORT` dynamically (`${PORT:-8000}`).
27. **Browser-facing API URL bug in `docker-compose.yml`** — Frontend build arg passes `VITE_API_URL=http://backend:8000`, which is unreachable from a user's browser on the host machine.
28. **SQLite volume binding** — `docker-compose.yml` bind-mounts `./backend/documind.db:/app/documind.db`, which can fail as a directory mount if the file doesn't exist yet; mounting a data directory is safer.
29. **Deprecated `python-dotenv` / `langchain-community` import paths** — Requirements are loosely pinned with no lock/constraints and no lightweight fallback for constrained environments.

---

## 3. Baseline Build Status

- Frontend `npm install && npm run build`: running in background task (will be recorded in `docs/PROJECT_STATUS.md`).
- Backend test suite: none existed in v2.0.0.

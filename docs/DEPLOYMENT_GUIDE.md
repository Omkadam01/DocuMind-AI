# Deployment Guide — DocuMind AI v3.0.0

## Backend — Railway
- **Project:** `DocuMind AI` (`546e0f16-2508-46cf-8960-62dde44b2df1`)
- **Service:** `DocuMind-AI` (`eb8e7019-1734-46a9-924e-3f1678f89081`)
- **Existing domain:** `https://documind-ai-production-6786.up.railway.app`
- **Root directory:** `backend`
- **Config:** `backend/railway.toml` binds dynamically to `${PORT:-8000}` and configures `/health` readiness checks.

Required environment variables on Railway:
- `GROQ_API_KEY` — Free API key from `https://console.groq.com`
- `DOCUMIND_SECRET_KEY` — Strong random string
- `DATA_DIR` — `/app/data` (recommended: attach a Railway persistent volume mounted at `/app/data`)
- `CORS_ORIGINS` — Comma-separated frontend origins (e.g. `https://your-app.vercel.app,http://localhost:3000`)
- `EMBEDDING_BACKEND` — `tfidf` (default low-memory mode) or `auto` if `sentence-transformers` is installed

## Frontend — Vercel
- **Root directory:** `frontend`
- **Build command:** `npm run build`
- **Output directory:** `dist`
- **Environment variable:** `VITE_API_URL=https://documind-ai-production-6786.up.railway.app`
- **SPA Routing:** Configured via `frontend/vercel.json`.

## Rollback Reference
- Safe Git tag before v3.0.0 changes: `backup/pre-v3.0.0` (`e9c3f6ead2827d194087310233407e7bcb355c65`).
- To roll back code: checkout `backup/pre-v3.0.0` and redeploy the previous Railway/Vercel builds.

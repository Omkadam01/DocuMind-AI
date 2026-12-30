# Contributing to DocuMind AI

Thank you for contributing to DocuMind AI!

## Local Development

1. Fork and clone the repository.
2. Create a feature branch from `main` (e.g. `feat/my-improvement`).
3. Backend setup:
   ```bash
   cd backend
   python -m venv .venv
   # Windows: .venv\Scripts\activate | macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env
   uvicorn main:app --reload --port 8000
   ```
4. Frontend setup:
   ```bash
   cd frontend
   npm install
   cp .env.example .env.local
   npm run dev
   ```

## Checks Before Opening a PR

- Run `pytest -v` in `backend/`.
- Run `python eval/run_eval.py` if you modify chunking or retrieval.
- Run `npm run build` in `frontend/`.
- Never commit API keys, `.env` files, or private uploaded documents.

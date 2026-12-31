# Known Limitations — DocuMind AI v3.0.0

1. **OCR for Scanned PDFs**: Image-only PDFs without embedded text layers are detected and rejected with a clear message. OCR (e.g. Tesseract) is intentionally omitted to stay within free/low-memory container limits.
2. **Dense Neural Embeddings Optional**: `sentence-transformers` and `faiss-cpu` are commented out in `backend/requirements.txt` to avoid ~2 GB PyTorch builds/OOMs on memory-constrained Render Free containers. The default runtime uses pure-Python/NumPy BM25 + TF-IDF cosine hybrid retrieval with RRF. Install the optional packages and set `EMBEDDING_BACKEND=auto` to enable `all-MiniLM-L6-v2` dense vectors.
3. **Single-Instance SQLite Rate Limiter & Storage**: Rate limiting is in-memory per process, and SQLite WAL targets single-instance deployments with a persistent volume (`DATA_DIR`). Horizontal multi-replica scaling requires moving state to PostgreSQL + Redis.
4. **Live AI Calls Require `GROQ_API_KEY`**: Without a configured key, the UI, authentication, ingestion, hybrid search, evidence inspector, and sample workspace intro work, while live generation endpoints return HTTP 503 with a clear configuration message (never fabricated responses).
5. **Vercel Project Linking**: The existing Vercel frontend project for DocuMind AI was not visible under the connected `Innovexxa` team in this session and needs user authorization or project selection before final production promotion.
6. **FFmpeg Video Rendering**: `ffmpeg` is not installed in the current host environment, so final MP4 rendering requires installing FFmpeg locally or running in CI/media environment.

## Public demo

Render Free can sleep while idle and requires a cold start on the next request. Accounts, documents, sessions, and generated artifacts may be lost when its temporary local storage is reset. Durable database and object storage are future work. Groq model listing confirms catalog access. Completion and streaming probes are required to confirm live inference, and provider quotas can temporarily interrupt generation.

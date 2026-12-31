# Release Notes — DocuMind AI v3.0.0

**Release Title:** *The Knowledge Atelier*  
**Release Date:** 2026-12-30  
**Author:** Om Kiran Kadam

## Highlights
- Complete visual redesign with original folded-folio SVG brand identity, Warm Alabaster light mode, Graphite dark mode, and System theme.
- Modular FastAPI backend (`backend/app/`) with PBKDF2 authentication, hashed bearer tokens, isolated guest/demo workspaces, and full ownership checks.
- Document files and SQLite WAL indexes live under `DATA_DIR`. Restart recovery depends on a retained storage volume. The public Render Free demo uses temporary storage.
- Hybrid BM25 + semantic cosine retrieval with Reciprocal Rank Fusion (RRF) and balanced multi-document allocation.
- True Server-Sent Events (SSE) streaming with `AbortController` stop/cancel and real XHR upload progress.
- Interactive Evidence Inspector with clickable `[C1]` citation pills, highlighted page text, and inline PDF preview.
- Dedicated Research Studio, Study Studio (flashcards, scored MCQ quizzes, definitions, notes), and Artifacts & Exports (`MD`, `TXT`, `CSV`, `PDF`, `DOCX`).
- Reproducible RAG benchmark (`Recall@1: 0.8333`, `Recall@3: 1.0000`, `MRR: 0.9167`, `1.51 ms` avg query latency on 2-doc synthetic corpus).
- Passing `pytest` backend suite (6/6), clean Vite production build, and GitHub Actions CI workflow.

## Production recovery

The public frontend is hosted on Vercel, and the backend runs on Render Free with BM25 and TF-IDF retrieval. The Groq migration targets GPT-OSS 120B and uses GPT-OSS 20B as the default fallback. Consult the QA report for production verification. The existing retrieval-only evaluation remains applicable to the retrieval pipeline. Generated answer quality and citation use require model-specific checks.

# Release Notes — DocuMind AI v3.0.0

**Release Title:** *The Knowledge Atelier*  
**Release Date:** 2026-12-30  
**Author:** Om Kiran Kadam

## Highlights
- Complete visual redesign with original folded-folio SVG brand identity, Warm Alabaster light mode, Graphite dark mode, and System theme.
- Modular FastAPI backend (`backend/app/`) with PBKDF2 authentication, hashed bearer tokens, isolated guest/demo workspaces, and full ownership checks.
- Persistent document storage (`DATA_DIR/uploads/`) and SQLite WAL chunk/page indexes — zero pickle deserialization and verified restart recovery.
- Hybrid BM25 + semantic cosine retrieval with Reciprocal Rank Fusion (RRF) and balanced multi-document allocation.
- True Server-Sent Events (SSE) streaming with `AbortController` stop/cancel and real XHR upload progress.
- Interactive Evidence Inspector with clickable `[C1]` citation pills, highlighted page text, and inline PDF preview.
- Dedicated Research Studio, Study Studio (flashcards, scored MCQ quizzes, definitions, notes), and Artifacts & Exports (`MD`, `TXT`, `CSV`, `PDF`, `DOCX`).
- Reproducible RAG benchmark (`Recall@1: 0.8333`, `Recall@3: 1.0000`, `MRR: 0.9167`, `1.51 ms` avg query latency on 2-doc synthetic corpus).
- Passing `pytest` backend suite (6/6), clean Vite production build, and GitHub Actions CI workflow.

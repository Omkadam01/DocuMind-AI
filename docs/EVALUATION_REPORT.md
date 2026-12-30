# Evaluation Report — DocuMind AI v3.0.0

All numbers below were measured directly by running `python eval/run_eval.py` in `backend/` on 2026-12-30. Raw output is saved in `backend/eval/results.json`.

## Configuration
- **Retriever:** `HybridRetriever` (BM25 + TF-IDF Cosine fused via Reciprocal Rank Fusion, `rrf_k=60`)
- **Corpus:** 2 original sample PDFs (`Hybrid_RAG_Architecture_Brief_2026.pdf`, `Grid_Scale_Solar_Storage_Economics.pdf`)
- **Total chunks:** 5
- **Chunking:** `chunk_size=700 chars`, `chunk_overlap=120 chars`
- **Queries evaluated:** 6 domain-specific factual questions

## Measured Results

| Metric | Value |
|---|---|
| Ingestion time (2 PDFs) | **1,371.7 ms** |
| Recall@1 | **0.8333** (5 / 6) |
| Recall@3 | **1.0000** (6 / 6) |
| Mean Reciprocal Rank (MRR) | **0.9167** |
| Average query latency | **1.51 ms** |

## Limitations
This is a **small, controlled, deterministic retrieval benchmark** over 2 original synthetic PDFs using the lightweight TF-IDF cosine + BM25 backend. It does not measure LLM answer faithfulness, Time-to-First-Token (TTFT) against Groq's live network API, or retrieval recall on large noisy multi-hundred-PDF corpora. Re-run `eval/run_eval.py` with domain-specific corpora and `sentence-transformers` enabled before generalizing results.

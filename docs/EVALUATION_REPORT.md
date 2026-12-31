# Evaluation Report — DocuMind AI v3.0.0

All results below were measured directly by running `backend/eval/run_benchmark_v2.py` on **2026-12-30**. Raw JSON output is stored in `backend/eval/benchmark_v2_results.json`.

## Expanded Corpus & Query Design
- **Corpus:** 4 original multi-page PDFs (`Hybrid_RAG_Architecture_Brief_2026.pdf`, `Grid_Scale_Solar_Storage_Economics.pdf`, `SQLite_WAL_Persistence_Patterns.pdf`, `Web_API_Security_Checklist.pdf`)
- **Total chunks:** 13 (`chunk_size=550 chars`, `chunk_overlap=100 chars`)
- **Ingestion time:** `1,174.43 ms`
- **Queries:** 16 total (10 single-document factual, 3 cross-document, 3 unanswerable / insufficient-evidence)

## Measured Retrieval Comparison

| Retriever Mode | Recall@1 | Recall@3 | MRR | Avg Latency | Avg Answerable Top Score | Avg Unanswerable Top Score | Unanswerable Rejection |
|---|---:|---:|---:|---:|---:|---:|---:|
| **BM25-only** | **0.9231** | **0.9231** | **0.9423** | **1.49 ms** | 7.870 | 1.218 | **100.0%** (threshold `2.2`) |
| **TF-IDF Cosine** | 0.8462 | **0.9231** | 0.9038 | 2.12 ms | 0.261 | 0.076 | **100.0%** (threshold `0.25`) |
| **Hybrid RRF (BM25 + TF-IDF)** | 0.8462 | **0.9231** | 0.9038 | 5.38 ms | 7.861 | 1.218 | **100.0%** (threshold `2.2`) |

## Analysis & Honest Findings
- On exact-identifier technical queries (`k=60`, `busy_timeout=5000`, `120,000`, `84-88%`), **BM25** achieved the highest Recall@1 (`0.9231`) and lowest latency (`1.49 ms`).
- All three modes achieved clean separation between answerable and unanswerable queries (`100%` rejection at simple calibrated thresholds).
- `sentence-transformers` is present locally on the developer workstation, but **intentionally omitted** from default Railway `backend/requirements.txt` to avoid ~2 GB PyTorch builds and OOM failures on free/hobby containers.

## Limitations
This is a controlled synthetic benchmark over 4 original technical documents. Results do not measure live Groq network TTFT, answer faithfulness across open-ended essays, or performance on hundreds of scanned/noisy PDFs.

"""Generate the verified DocuMind AI v3.0.0 Technical Project Report (PDF + DOCX)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.services.export import export_docx, export_pdf

eval_data = json.loads((ROOT / "backend/eval/results.json").read_text(encoding="utf-8"))

TITLE = "DocuMind AI v3.0.0 — Technical Project Report"

REPORT_BODY = f"""## Abstract
DocuMind AI v3.0.0 ("The Knowledge Atelier") upgrades a single-file PDF question-answering chatbot into a modular, evidence-grounded AI workspace for document analysis, research, learning, and knowledge discovery. Built with React 18, Vite, Tailwind CSS, FastAPI, SQLite WAL persistence, Hybrid RAG (BM25 + semantic cosine + Reciprocal Rank Fusion), true Server-Sent Events (SSE) streaming, and Groq LLaMA 3.3, the release introduces authentication, cross-user workspace isolation, persistent document storage, multi-format ingestion, an interactive Evidence Inspector, Research Studio, Study Studio, and multi-format artifact exports.

## 1. Problem Statement
Earlier document chatbots suffer from critical production and usability flaws: missing authentication and ownership enforcement, ephemeral in-memory vector stores that lose indexes on server restart, simulated client-side response streaming, fragile substring-based page citations, truncated document summaries, unrestricted CORS policies, and generic single-theme interfaces.

## 2. Objectives
- Preserve and elevate existing PDF RAG workflows while adding DOCX, TXT, and Markdown support.
- Enforce user-level authentication and cross-user isolation across all endpoints.
- Guarantee restart-safe persistence of original files, pages, chunks, and sessions without pickle deserialization.
- Deliver true SSE token streaming with cancellation and real XHR upload progress.
- Anchor every claim to verifiable inline citations inspectable against exact source pages.
- Provide dedicated Research Studio, Study Studio, and editable Artifacts with PDF/DOCX/CSV/MD/TXT exports.

## 3. System Architecture
The backend is refactored from a single 459-line file into clean layered modules under backend/app/: core (config, SQLite WAL database, logging), security (PBKDF2-HMAC-SHA256 auth, SHA-256 hashed bearer tokens, upload magic-byte validation, sliding-window rate limiting), rag (page-aware ingestion, hybrid BM25 + semantic RRF retriever, injection-guarded prompts), repositories (ownership-scoped CRUD), services (Groq streaming LLM, DuckDuckGo search, Research Studio, Study Studio, export writers, demo PDF generator), and api (REST + SSE routes).

## 4. RAG Pipeline Methodology
- Page-Aware Ingestion: PDF (pypdf), DOCX (stdlib OpenXML XML parser), TXT, and Markdown files are validated by extension, size (<=25 MB), magic bytes, and page count (<=250). Original bytes are retained in DATA_DIR/uploads/ and deduplicated via SHA-256.
- Chunking: Recursive boundary splitting runs per page (900 characters, 150-character overlap) with immutable chunk IDs encoding document_id, page_number, and chunk_index.
- Hybrid Retrieval: Combines BM25Okapi lexical scoring with semantic cosine ranking (sentence-transformers all-MiniLM-L6-v2 when installed, lightweight TF-IDF cosine fallback otherwise) fused via Reciprocal Rank Fusion (k=60) and balanced multi-document selection.
- Grounded Generation: System instructions are isolated from untrusted retrieved text inside <document_context> and <web_context> tags with explicit prompt-injection mitigation rules.

## 5. Design System — The Knowledge Atelier
The v3.0 interface replaces dark neon glassmorphism with a warm editorial alabaster light theme (#FAF8F4), deep graphite dark theme (#101214), and muted mineral jade/teal accent (#0F766E light / #2DD4BF dark). Typography pairs Instrument Serif display headings, Inter UI copy, and JetBrains Mono citations and code. A custom geometric folded-folio SVG mark serves as logo, favicon, and social banner.

## 6. Security & Privacy
Passwords use salted PBKDF2-HMAC-SHA256 (120,000 iterations). Bearer tokens are stored hashed in SQLite. Legacy unowned v2 uploaded_docs rows are quarantined into legacy_quarantine. CORS uses an explicit origin allowlist, and responses include X-Content-Type-Options, X-Frame-Options, and Referrer-Policy headers. Relevant retrieved excerpts are sent to Groq only when users submit queries.

## 7. Experimental Evaluation
Measured by running backend/eval/run_eval.py on {eval_data['corpus_docs']} original sample PDFs ({eval_data['total_chunks']} chunks, {eval_data['num_queries']} queries):
- Ingestion Time: {eval_data['ingestion_ms']} ms
- Recall@1: {eval_data['recall_at_1']}
- Recall@3: {eval_data['recall_at_3']}
- Mean Reciprocal Rank (MRR): {eval_data['mrr']}
- Average Query Latency: {eval_data['avg_query_latency_ms']} ms

Limitation: This deterministic benchmark uses a small 2-document synthetic corpus with the TF-IDF cosine + BM25 backend. Results should not be generalized to large noisy corpora without domain-specific evaluation.

## 8. Testing & Verification Results
- Backend pytest suite: 6 passed, 0 failed (health/readiness, auth & cross-user isolation, upload validation & SHA-256 dedup, persistence across restart, SSE streaming & general mode, demo workspace + research + study + MD/TXT/CSV/PDF/DOCX exports).
- Frontend production build (Vite 5.4.21): Passed with code-splitting across 5 chunks (index.js 231.20 kB / 70.05 kB gzip).

## 9. Deployment Topology
- Backend: Railway service DocuMind-AI configured with dynamic ${{PORT:-8000}} and /health readiness checks.
- Frontend: Vercel SPA configured via frontend/vercel.json and VITE_API_URL.
- Backup rollback tag: backup/pre-v3.0.0 (e9c3f6ead2827d194087310233407e7bcb355c65).

## 10. Known Limitations & Future Improvements
- Scanned/image-only PDFs are rejected clearly (OCR deferred for low-memory containers).
- Neural dense embeddings (sentence-transformers) are optional to avoid ~2 GB PyTorch builds on free-tier containers.
- Multi-replica scaling would migrate SQLite + in-memory rate limiting to PostgreSQL + Redis.
- Future additions include Playwright visual regression suites and FFmpeg-rendered product walkthrough videos.
"""

citations = [
    {"id": "R1", "kind": "document", "filename": "backend/eval/results.json", "page_number": 1},
    {"id": "R2", "kind": "document", "filename": "docs/QA_REPORT.md", "page_number": 1},
    {"id": "R3", "kind": "document", "filename": "docs/ARCHITECTURE.md", "page_number": 1},
]

out_dir = ROOT / "docs"
out_dir.mkdir(parents=True, exist_ok=True)
pdf_bytes = export_pdf(TITLE, REPORT_BODY, citations)
docx_bytes = export_docx(TITLE, REPORT_BODY, citations)

(out_dir / "DocuMind_AI_v3.0_Technical_Report.pdf").write_bytes(pdf_bytes)
(out_dir / "DocuMind_AI_v3.0_Technical_Report.docx").write_bytes(docx_bytes)
print(f"PDF written: {len(pdf_bytes)} bytes")
print(f"DOCX written: {len(docx_bytes)} bytes")

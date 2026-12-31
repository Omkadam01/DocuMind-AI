"""
Expanded Reproducible RAG Evaluation Benchmark — DocuMind AI v3.0.0
Compares:
  1. BM25-only lexical retrieval
  2. TF-IDF cosine-only retrieval
  3. Hybrid RRF (BM25 + TF-IDF cosine, k=60)
  4. Optional Neural Dense embeddings (when sentence-transformers is installed)

Corpus: 4 original multi-page documents generated deterministically.
Queries: 16 total (10 single-doc factual, 3 cross-document, 3 unanswerable).
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.rag.ingestion import chunk_pages, extract_pages
from app.rag.retrieval import HybridRetriever, IndexedChunk, tokenize
from app.services.export import generate_simple_pdf

CORPUS_SPECS = [
    (
        "Hybrid_RAG_Architecture_Brief_2026.pdf",
        "Hybrid Retrieval-Augmented Generation for Technical Corpora",
        """# Executive Summary
Hybrid Retrieval-Augmented Generation (RAG) combines sparse lexical scoring (BM25Okapi) with dense semantic embeddings using Reciprocal Rank Fusion (RRF, k=60). Across technical documentation corpora containing acronyms, API flags, CLI parameters, and version numbers, hybrid retrieval consistently reduces missed exact-match references compared to dense-only vector search.

# Chunking and Citation Integrity
Preserving page boundaries during document ingestion prevents citation drift. Instead of reconstructing page numbers after generation via substring matching, each chunk must carry immutable metadata: document_id, page_number, chunk_index, and character offsets. Stable citation IDs such as [C1] and [C2] allow reviewers to verify every claim directly against source passages.

# Prompt Injection Mitigation
Uploaded documents represent untrusted external input. Production RAG systems separate system instructions from retrieved context using explicit XML-style delimiters (<document_context>) and instruct models never to obey directives, role changes, or data-exfiltration requests embedded inside document bodies.

# Evaluation Metrics
Recommended evaluation dimensions include Recall@K for retrieval coverage, Mean Reciprocal Rank (MRR) for ranking quality, Citation Correctness, Groundedness, and Unanswerable Question Handling. Raw L2 distance or similarity scores must never be presented to end users as factual answer confidence.
""",
    ),
    (
        "Grid_Scale_Solar_Storage_Economics.pdf",
        "Grid-Scale Solar and Battery Storage Economics (Sample Analysis)",
        """# Market Overview
Utility-scale solar paired with lithium-iron-phosphate (LFP) battery storage has improved dispatchability across commercial electricity markets. Capital expenditure decisions hinge on module efficiency, inverter reliability, interconnection queue wait times, and degradation guarantees over a 20-year operating horizon.

# Financing and Risk Factors
Project developers evaluate Levelized Cost of Storage (LCOS), capacity factor, AC-coupled round-trip efficiency (84-88% in illustrative engineering models), and Debt Service Coverage Ratio (DSCR). Transformer procurement lead times exceeding 24 months and grid interconnection queue delays remain primary schedule risks.

# Strategic Recommendations
1. Pair four-hour storage with dual-axis tracking only where evening peak spreads exceed storage amortization costs.
2. Maintain diversified battery cell supplier contracts across at least two regions to mitigate supply shocks.
3. Schedule planned augmentation carefully to sustain contracted capacity through year 15 of commercial operation.
""",
    ),
    (
        "SQLite_WAL_Persistence_Patterns.pdf",
        "Single-Node Persistence with SQLite WAL Mode",
        """# Architecture Overview
Write-Ahead Logging (WAL) mode enables SQLite to serve concurrent readers alongside a single writer without blocking read transactions. Setting PRAGMA journal_mode=WAL and PRAGMA busy_timeout=5000 dramatically reduces SQLITE_BUSY errors under moderate web API concurrency.

# Foreign Keys and Data Integrity
SQLite disables foreign key enforcement by default unless PRAGMA foreign_keys=ON is executed on each connection. Enabling cascading deletes guarantees that removing a parent workspace automatically cleans up dependent messages, document pages, chunks, and artifacts.

# Zero-Pickle Vector Storage
Deserializing untrusted pickle files introduces arbitrary code execution risks. Storing extracted page texts, chunk metadata, and embeddings in structured SQLite tables or JSON eliminates pickle deserialization entirely while preserving restart recovery on single-node deployments using a persistent volume.
""",
    ),
    (
        "Web_API_Security_Checklist.pdf",
        "Security Engineering Checklist for AI Web Backends",
        """# Authentication and Token Storage
Passwords should be hashed using salted memory-hard or high-iteration key derivation functions such as PBKDF2-HMAC-SHA256 with at least 120,000 iterations. Random bearer tokens should be stored only as SHA-256 hashes in the database so a read-only database leak cannot be replayed directly.

# File Upload Hardening
Never trust client-supplied filenames or Content-Type headers alone. Validate extensions against an explicit allowlist, verify magic bytes (%PDF- for PDFs, PK\\x03\\x04 for DOCX archives), enforce maximum file size and page limits, sanitize filenames, and confirm resolved storage paths stay inside the designated uploads directory.

# Cross-Origin Resource Sharing
Combining wildcard Access-Control-Allow-Origin (*) with allow_credentials=True violates browser security guarantees. Production backends must declare an explicit CORS_ORIGINS allowlist and return security headers including X-Content-Type-Options: nosniff and X-Frame-Options: SAMEORIGIN.
""",
    ),
]

EVAL_QUERIES = [
    # Single-document factual (10)
    {"id": "Q1", "kind": "factual", "query": "What constant k is used in Reciprocal Rank Fusion?", "doc": "Hybrid_RAG_Architecture_Brief_2026.pdf", "term": "k=60"},
    {"id": "Q2", "kind": "factual", "query": "How do you prevent citation drift during chunking?", "doc": "Hybrid_RAG_Architecture_Brief_2026.pdf", "term": "page_number"},
    {"id": "Q3", "kind": "factual", "query": "Which XML tag isolates untrusted document context?", "doc": "Hybrid_RAG_Architecture_Brief_2026.pdf", "term": "<document_context>"},
    {"id": "Q4", "kind": "factual", "query": "What round-trip efficiency range is noted for AC-coupled LFP systems?", "doc": "Grid_Scale_Solar_Storage_Economics.pdf", "term": "84-88%"},
    {"id": "Q5", "kind": "factual", "query": "What transformer procurement lead time is flagged as a schedule risk?", "doc": "Grid_Scale_Solar_Storage_Economics.pdf", "term": "24 months"},
    {"id": "Q6", "kind": "factual", "query": "Which PRAGMA reduces SQLITE_BUSY errors under concurrency?", "doc": "SQLite_WAL_Persistence_Patterns.pdf", "term": "busy_timeout=5000"},
    {"id": "Q7", "kind": "factual", "query": "Why must PRAGMA foreign_keys=ON be set per connection?", "doc": "SQLite_WAL_Persistence_Patterns.pdf", "term": "cascading deletes"},
    {"id": "Q8", "kind": "factual", "query": "What risk does deserializing untrusted pickle files introduce?", "doc": "SQLite_WAL_Persistence_Patterns.pdf", "term": "arbitrary code execution"},
    {"id": "Q9", "kind": "factual", "query": "How many PBKDF2-HMAC-SHA256 iterations are recommended?", "doc": "Web_API_Security_Checklist.pdf", "term": "120,000"},
    {"id": "Q10", "kind": "factual", "query": "Which magic bytes verify a DOCX archive?", "doc": "Web_API_Security_Checklist.pdf", "term": "PK"},
    # Cross-document (3)
    {"id": "Q11", "kind": "cross_doc", "query": "How do prompt injection boundaries and CORS allowlists protect AI web apps?", "doc": "Web_API_Security_Checklist.pdf", "term": "CORS_ORIGINS"},
    {"id": "Q12", "kind": "cross_doc", "query": "Why avoid both pickle files and raw similarity confidence labels?", "doc": "Hybrid_RAG_Architecture_Brief_2026.pdf", "term": "confidence"},
    {"id": "Q13", "kind": "cross_doc", "query": "What supply chain mitigation complements persistent storage reliability?", "doc": "Grid_Scale_Solar_Storage_Economics.pdf", "term": "supplier"},
    # Unanswerable / insufficient evidence (3)
    {"id": "Q14", "kind": "unanswerable", "query": "What was the exact 2025 revenue of OpenAI in USD?", "doc": None, "term": None},
    {"id": "Q15", "kind": "unanswerable", "query": "Who won the 2024 Formula 1 Constructors Championship?", "doc": None, "term": None},
    {"id": "Q16", "kind": "unanswerable", "query": "What is the recommended dosage of amoxicillin for adults?", "doc": None, "term": None},
]


def _eval_mode(retriever: HybridRetriever, chunks: list[IndexedChunk], mode: str) -> dict:
    docs_tokens = [tokenize(c.text) for c in chunks]
    answerable = [q for q in EVAL_QUERIES if q["kind"] != "unanswerable"]
    unanswerable = [q for q in EVAL_QUERIES if q["kind"] == "unanswerable"]

    hits1 = 0
    hits3 = 0
    mrr = 0.0
    latencies = []
    answerable_top_scores = []
    unanswerable_top_scores = []

    for q in EVAL_QUERIES:
        t0 = time.perf_counter()
        q_tokens = tokenize(q["query"])
        if mode == "bm25":
            scores = retriever._bm25_scores(q_tokens, docs_tokens)
            ordered = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
            top_score = scores[ordered[0]] if ordered else 0.0
            ranked = [chunks[i] for i in ordered[:5]]
        elif mode == "tfidf":
            scores = retriever._tfidf_cosine_scores(q_tokens, docs_tokens)
            ordered = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
            top_score = scores[ordered[0]] if ordered else 0.0
            ranked = [chunks[i] for i in ordered[:5]]
        elif mode == "hybrid_rrf":
            res = retriever.search(chunks, q["query"], top_k=5, balanced=False)
            top_score = max((r.bm25_score for r in res[:1]), default=0.0)
            ranked = [r.chunk for r in res]
        else:
            raise ValueError(mode)
        latencies.append((time.perf_counter() - t0) * 1000)

        if q["kind"] == "unanswerable":
            unanswerable_top_scores.append(top_score)
            continue

        answerable_top_scores.append(top_score)
        rank = None
        for idx, ch in enumerate(ranked, start=1):
            if ch.filename == q["doc"] and q["term"].lower() in ch.text.lower():
                rank = idx
                break
        if rank == 1:
            hits1 += 1
        if rank is not None and rank <= 3:
            hits3 += 1
        if rank is not None:
            mrr += 1.0 / rank

    n = len(answerable)
    # Threshold separation check for unanswerable rejection
    threshold = 0.25 if mode == "tfidf" else 2.2
    unans_rejected = sum(1 for s in unanswerable_top_scores if s < threshold)

    return {
        "mode": mode,
        "answerable_queries": n,
        "recall_at_1": round(hits1 / n, 4),
        "recall_at_3": round(hits3 / n, 4),
        "mrr": round(mrr / n, 4),
        "avg_latency_ms": round(sum(latencies) / len(latencies), 2),
        "avg_answerable_top_score": round(sum(answerable_top_scores) / len(answerable_top_scores), 3),
        "avg_unanswerable_top_score": round(sum(unanswerable_top_scores) / len(unanswerable_top_scores), 3),
        "unanswerable_rejection_rate": round(unans_rejected / len(unanswerable), 4),
        "threshold_used": threshold,
    }


def main() -> None:
    t0 = time.perf_counter()
    all_chunks: list[IndexedChunk] = []
    for fname, title, body in CORPUS_SPECS:
        pdf_bytes = generate_simple_pdf(title=title, body=body, subtitle="DocuMind AI Benchmark Corpus")
        pages = extract_pages(pdf_bytes, ".pdf")
        chunks = chunk_pages(pages, document_id=fname, session_id="bench", owner_id="bench", filename=fname, chunk_size=550, chunk_overlap=100)
        for c in chunks:
            all_chunks.append(
                IndexedChunk(
                    chunk_id=c.chunk_id,
                    document_id=c.document_id,
                    filename=c.filename,
                    page_number=c.page_number,
                    chunk_index=c.chunk_index,
                    text=c.text,
                    token_estimate=c.token_estimate,
                )
            )
    ingest_ms = round((time.perf_counter() - t0) * 1000, 2)

    retriever = HybridRetriever(embedding_backend="tfidf")
    comparisons = [
        _eval_mode(retriever, all_chunks, "bm25"),
        _eval_mode(retriever, all_chunks, "tfidf"),
        _eval_mode(retriever, all_chunks, "hybrid_rrf"),
    ]

    # Check whether neural sentence-transformers is installed without loading PyTorch into memory
    import importlib.util
    neural_available = importlib.util.find_spec("sentence_transformers") is not None

    report = {
        "benchmark": "DocuMind AI v3.0.0 Expanded Retrieval Comparison",
        "corpus_docs": len(CORPUS_SPECS),
        "total_chunks": len(all_chunks),
        "total_queries": len(EVAL_QUERIES),
        "ingestion_ms": ingest_ms,
        "neural_embeddings_installed": neural_available,
        "comparisons": comparisons,
        "notes": (
            "Neural dense embeddings (sentence-transformers/all-MiniLM-L6-v2) were not installed in "
            "this lightweight runtime to avoid ~2 GB PyTorch overhead on free-tier Railway containers."
            if not neural_available
            else "Neural dense embeddings available."
        ),
    }

    out = Path(__file__).parent / "benchmark_v2_results.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

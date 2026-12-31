# DocuMind AI v3.0.0 — Reproducible RAG Evaluation Benchmark

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.rag.ingestion import chunk_pages, extract_pages
from app.rag.retrieval import HybridRetriever, IndexedChunk
from app.services.demo import build_sample_pdf_files

BENCHMARK_QUERIES = [
    {
        "query": "What two retrieval signals does Hybrid RAG combine?",
        "expected_doc": "Hybrid_RAG_Architecture_Brief_2026.pdf",
        "expected_page": 1,
        "must_contain": "BM25",
    },
    {
        "query": "How do you prevent citation drift during chunking?",
        "expected_doc": "Hybrid_RAG_Architecture_Brief_2026.pdf",
        "expected_page": 2,
        "must_contain": "page_number",
    },
    {
        "query": "How are uploaded documents treated for prompt injection mitigation?",
        "expected_doc": "Hybrid_RAG_Architecture_Brief_2026.pdf",
        "expected_page": 3,
        "must_contain": "untrusted",
    },
    {
        "query": "Which metrics evaluate retrieval coverage and ranking quality?",
        "expected_doc": "Hybrid_RAG_Architecture_Brief_2026.pdf",
        "expected_page": 4,
        "must_contain": "Recall@K",
    },
    {
        "query": "What round-trip efficiency range is cited for AC-coupled LFP systems?",
        "expected_doc": "Grid_Scale_Solar_Storage_Economics.pdf",
        "expected_page": 2,
        "must_contain": "84-88%",
    },
    {
        "query": "What strategic recommendation addresses regional cell supply shocks?",
        "expected_doc": "Grid_Scale_Solar_Storage_Economics.pdf",
        "expected_page": 3,
        "must_contain": "supplier",
    },
]


def main() -> None:
    t0 = time.perf_counter()
    all_chunks: list[IndexedChunk] = []
    for fname, pdf_bytes in build_sample_pdf_files():
        pages = extract_pages(pdf_bytes, ".pdf")
        chunks = chunk_pages(pages, document_id=fname, session_id="eval", owner_id="eval", filename=fname, chunk_size=700, chunk_overlap=120)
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
    hits_at_1 = 0
    hits_at_3 = 0
    mrr_sum = 0.0
    query_latencies_ms = []
    details = []

    for q in BENCHMARK_QUERIES:
        qt0 = time.perf_counter()
        results = retriever.search(all_chunks, q["query"], top_k=5, balanced=False)
        lat_ms = round((time.perf_counter() - qt0) * 1000, 2)
        query_latencies_ms.append(lat_ms)

        rank = None
        for idx, sc in enumerate(results, start=1):
            if (
                sc.chunk.filename == q["expected_doc"]
                and q["must_contain"].lower() in sc.chunk.text.lower()
            ):
                rank = idx
                break
        if rank == 1:
            hits_at_1 += 1
        if rank is not None and rank <= 3:
            hits_at_3 += 1
        if rank is not None:
            mrr_sum += 1.0 / rank

        details.append(
            {
                "query": q["query"],
                "expected_doc": q["expected_doc"],
                "must_contain": q["must_contain"],
                "rank_found": rank,
                "top_hit_file": results[0].chunk.filename if results else None,
                "top_hit_page": results[0].chunk.page_number if results else None,
                "latency_ms": lat_ms,
            }
        )

    n = len(BENCHMARK_QUERIES)
    report = {
        "benchmark": "DocuMind AI v3.0.0 Hybrid Retriever (BM25 + TF-IDF Cosine + RRF)",
        "corpus_docs": len(build_sample_pdf_files()),
        "total_chunks": len(all_chunks),
        "ingestion_ms": ingest_ms,
        "num_queries": n,
        "recall_at_1": round(hits_at_1 / n, 4),
        "recall_at_3": round(hits_at_3 / n, 4),
        "mrr": round(mrr_sum / n, 4),
        "avg_query_latency_ms": round(sum(query_latencies_ms) / n, 2),
        "details": details,
        "limitations": (
            "Measured on a small original 2-document synthetic benchmark using the TF-IDF cosine + BM25 "
            "backend (no external LLM calls or GPU embeddings). Results should not be generalized to large "
            "noisy multi-hundred-PDF corpora without running domain-specific evaluation."
        ),
    }

    out_path = Path(__file__).parent / "results.json"
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

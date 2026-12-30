"""Original sample documents for isolated recruiter-friendly demo workspaces."""

from __future__ import annotations

from typing import List, Tuple

from app.services.export import generate_simple_pdf

SAMPLE_DOCS: List[Tuple[str, str, str]] = [
    (
        "Hybrid_RAG_Architecture_Brief_2026.pdf",
        "Hybrid Retrieval-Augmented Generation for Technical Corpora",
        """# Executive Summary
Hybrid Retrieval-Augmented Generation (RAG) combines sparse lexical scoring (BM25) with dense semantic embeddings using Reciprocal Rank Fusion (RRF). Across technical documentation corpora containing acronyms, API flags, and mathematical notation, hybrid retrieval consistently reduces missed exact-match references compared to dense-only vector search.

# Page 2: Chunking and Citation Integrity
Preserving page boundaries during document ingestion prevents citation drift. Instead of reconstructing page numbers after generation via substring matching, each chunk must carry immutable metadata: document_id, page_number, chunk_index, and character offsets. Stable citation IDs such as [C1] and [C2] let reviewers verify claims directly against source passages.

# Page 3: Prompt Injection Mitigation
Uploaded documents represent untrusted external input. Production RAG systems separate system instructions from retrieved context using explicit delimiters and instruct models never to obey directives embedded inside document bodies.

# Page 4: Evaluation Metrics
Recommended evaluation dimensions include Recall@K for retrieval coverage, Mean Reciprocal Rank (MRR) for ranking quality, Citation Correctness, Groundedness, and Unanswerable Question Handling. Retrieval scores should not be presented to end users as factual answer confidence.
""",
    ),
    (
        "Grid_Scale_Solar_Storage_Economics.pdf",
        "Grid-Scale Solar and Battery Storage Outlook (Sample Business Brief)",
        """# Market Overview
This original sample document illustrates business analysis workflows in DocuMind AI. Utility-scale solar paired with lithium-iron-phosphate (LFP) battery storage has improved dispatchability across commercial electricity markets. Capital expenditure decisions hinge on module efficiency, inverter reliability, interconnection queue wait times, and degradation guarantees.

# Page 2: Financing & Risk Analysis
Project developers evaluate Levelized Cost of Storage (LCOS), capacity factor, round-trip efficiency (typically 84-88% for AC-coupled LFP systems in illustrative engineering models), and debt service coverage ratio. Delays in transformer procurement and grid interconnection remain major schedule risks.

# Page 3: Strategic Recommendations
1. Pair four-hour storage with dual-axis tracking only where evening peak spreads exceed storage amortization costs.
2. Maintain diversified cell supplier contracts to mitigate regional supply shocks.
3. Monitor augmentation schedules carefully to sustain contracted capacity through year 15.
""",
    ),
]


def build_sample_pdf_files() -> List[tuple[str, bytes]]:
    return [
        (filename, generate_simple_pdf(title=title, body=body, subtitle="DocuMind AI — Original Sample Document (Demo Fixture)"))
        for filename, title, body in SAMPLE_DOCS
    ]

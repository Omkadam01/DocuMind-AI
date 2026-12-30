# RAG Pipeline — DocuMind AI v3.0.0

## 1. Page-Aware Ingestion (`backend/app/rag/ingestion.py`)
- Supported formats: **PDF** (`pypdf`), **DOCX** (stdlib OpenXML XML parser), **TXT**, and **Markdown**.
- Validates extension, non-empty payload, size limit (`MAX_FILE_SIZE_MB=25`), magic bytes (`%PDF-`, `PK\x03\x04`, non-binary text), encrypted PDFs, empty/scanned PDFs, and page limit (`MAX_PDF_PAGES=250`).
- Computes SHA-256 hash to prevent duplicate indexing inside the same workspace.
- Retains original bytes under `DATA_DIR/uploads/{document_id}{ext}` and stores per-page text in SQLite (`document_pages`).
- Splits text **per page** using a character-based recursive boundary splitter (`chunk_size=900 chars`, `chunk_overlap=150 chars`, with approximate token estimates `~len/4`). This eliminates v2.0's fragile substring page reconstruction and corrects the old docs that called character sizes "tokens".
- Assigns immutable `chunk_id` (`{document_id}:p{page_number}:c{chunk_index}`), preserving exact provenance across restarts.

## 2. Hybrid Retrieval (`backend/app/rag/retrieval.py`)
- Combines **BM25 lexical scoring** (handles exact acronyms, flags, numbers, and rare domain terms) with **semantic cosine ranking**:
  - Uses `sentence-transformers/all-MiniLM-L6-v2` automatically when installed (`EMBEDDING_BACKEND=auto`).
  - Falls back cleanly to **TF-IDF cosine similarity** when `sentence-transformers` is not installed (zero PyTorch memory overhead on constrained hosts).
- Fuses rankings using **Reciprocal Rank Fusion (RRF)**: `score = 1/(k + rank_bm25) + 1/(k + rank_semantic)` with `k=60`, plus a small exact-phrase boost.
- Deduplicates near-identical chunk prefixes.
- Applies **balanced multi-document allocation** when querying across multiple documents so one long file cannot crowd out shorter ones.
- Assigns stable citation markers (`[C1]`, `[C2]`, …) tied directly to `document_id`, `filename`, `page_number`, and passage text.

## 3. Prompting & Grounding (`backend/app/rag/prompts.py`)
- Strict `system` vs `user` message separation.
- Wraps retrieved text in `<document_context>` and `<web_context>` tags with explicit prompt-injection resistance instructions.
- Supports 5 modes: `document`, `general`, `web`, `comparative`, and `research`.
- Never displays raw retrieval distance scores as factual answer confidence.

## 4. Persistence (Zero Pickle)
All chunk text, page text, metadata, and retained files live on disk under `DATA_DIR` using SQLite WAL mode. Restarting the backend immediately preserves full retrieval and citation capability with no pickle deserialization risks.

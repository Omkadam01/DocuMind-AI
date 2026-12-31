# Architecture & Diagrams — DocuMind AI v3.0.0

## High-Level System Architecture

```mermaid
flowchart TB
  subgraph Client["Frontend (Vercel — React 18 + Vite)"]
    UI["Knowledge Atelier UI (Light/Dark/System)"]
    Store["Zustand State Store"]
    API["Axios + Fetch SSE Client"]
  end

  subgraph Server["Backend (Render Free — FastAPI)"]
    Routes["API Routes (backend/app/api/routes.py)"]
    Auth["AuthService (PBKDF2 + Hashed Tokens)"]
    Limiter["Sliding-Window Rate Limiter"]
    Repo["WorkspaceRepository"]
    Ingest["Page-Aware Ingestion (PDF/DOCX/TXT/MD)"]
    RAG["HybridRetriever (BM25 + Semantic + RRF)"]
    Prompt["Prompt Builder (Injection Guard + Citations)"]
    Research["Research Studio Service"]
    Study["Study Studio Service"]
    Export["Export Service (MD/TXT/CSV/PDF/DOCX)"]
  end

  subgraph Persistence["Persistent Storage (DATA_DIR)"]
    DB[("SQLite WAL (documind.db)")]
    Files["Original Files (DATA_DIR/uploads/)"]
  end

  subgraph External["External Services"]
    Groq["Groq API (GPT-OSS 120B / 20B)"]
    DDG["DuckDuckGo Search (Optional)"]
  end

  UI --> Store --> API
  API -->|REST / XHR / SSE| Routes
  Routes --> Auth --> Limiter
  Routes --> Repo
  Repo --> Ingest --> Files
  Ingest --> DB
  Repo --> DB
  Routes --> RAG --> Prompt --> Groq
  Routes --> Research --> Groq
  Routes --> Study --> Groq
  Routes --> DDG
  Routes --> Export
```

## Streaming Generation & Evidence Flow

```mermaid
sequenceDiagram
  actor User
  participant FE as React ChatArea
  participant BE as FastAPI /ask/stream
  participant RAG as HybridRetriever
  participant LLM as Groq Streaming API

  User->>FE: Submit question (AbortController active)
  FE->>BE: POST /ask/stream (Bearer token)
  BE->>RAG: Search session chunks (BM25 + Semantic + RRF)
  RAG-->>BE: Ranked chunks [C1..Ck] with page numbers
  BE-->>FE: SSE event: status (retrieval count)
  BE-->>FE: SSE event: citations (structured evidence)
  BE->>LLM: stream=True (system guard + context tags)
  loop Token stream
    LLM-->>BE: token delta
    BE-->>FE: SSE event: token
  end
  BE->>BE: Persist messages & citations in SQLite
  BE-->>FE: SSE event: done (model, follow_ups)
```

## Backend Directory Structure

- `backend/main.py` — Thin ASGI entrypoint calling `create_app()`.
- `backend/app/core/` — Configuration, SQLite WAL database & migrations, logging.
- `backend/app/security/` — Auth, PBKDF2 hashing, bearer tokens, upload validation, rate limiting.
- `backend/app/rag/` — Page-aware ingestion, hybrid BM25/semantic RRF retriever, prompt builder.
- `backend/app/repositories/` — Ownership-scoped persistence for sessions, messages, documents, chunks, artifacts.
- `backend/app/services/` — Groq LLM streaming, web search, research studio, study studio, exporters, demo PDFs.
- `backend/app/api/` — FastAPI routes and SSE streaming endpoint.
- `backend/tests/` — Deterministic `pytest` suite.
- `backend/eval/` — Reproducible RAG benchmark script and measured results JSON.

## Provider and storage

The Groq adapter requests hidden reasoning and reads only visible content from completions and SSE deltas. It can try the configured fallback before emitting visible text. The API records the serving model after a complete answer. The Render Free backend uses temporary SQLite and upload storage with BM25 and TF-IDF retrieval.

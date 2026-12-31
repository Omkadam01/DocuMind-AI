<div align="center">

<img src="frontend/public/brand/social-banner.svg" alt="DocuMind AI v3.0 — The Knowledge Atelier" width="100%" />

# DocuMind AI v3.0

**Turn information into intelligence.**

An evidence-grounded AI workspace for document analysis, research, learning, and knowledge discovery — built with React 18, FastAPI, Hybrid RAG (BM25 + Semantic RRF), True SSE Streaming, and Groq GPT-OSS.

[![CI](https://github.com/Omkadam01/DocuMind-AI/actions/workflows/ci.yml/badge.svg)](https://github.com/Omkadam01/DocuMind-AI/actions)
![Version](https://img.shields.io/badge/release-v3.0.0-0f766e?style=flat-square)
![Backend](https://img.shields.io/badge/FastAPI-Python%203.11+-009688?style=flat-square)
![Frontend](https://img.shields.io/badge/React%2018-Vite%205-2563eb?style=flat-square)

</div>

---

## Overview

DocuMind AI v3.0 transforms the original single-file PDF chatbot into a modular, multi-studio research workspace designed around **verifiable evidence** and **The Knowledge Atelier** design system (Light, Dark, and System themes).

Key capabilities:
- **Public Landing Page & Isolated Sample Workspace** — one-click demo workspace preloaded with two original PDFs.
- **Hybrid RAG Retrieval** — BM25 lexical scoring + semantic cosine ranking (optional `sentence-transformers` with lightweight TF-IDF fallback) fused via Reciprocal Rank Fusion (RRF) and balanced multi-document allocation.
- **True Server-Sent Events (SSE) Streaming** — live token streaming over `/ask/stream` with `AbortController` stop/cancel, pipeline status indicators, retry, regenerate, and edit-and-resubmit.
- **Evidence Inspector** — resizable drawer displaying exact filename, page number, highlighted passage text, PDF preview toggle, and distinct web sources.
- **Document Library** — PDF, DOCX, TXT, and Markdown uploads with real XHR progress, SHA-256 deduplication, tags, search, sorting, reindex, and delete.
- **Research Studio** — budget-aware synthesis across start/middle/end pages for Executive Summaries, Cross-Document Comparisons, Key Findings, Contradictions, Methodology, Research Gaps, and Structured Tables.
- **Study Studio** — flashcards, graded MCQ quizzes with explanations, key definitions, and structured study notes.
- **Artifacts & Real Exports** — edit saved outputs and export directly to **Markdown, TXT, CSV, PDF, and OpenXML DOCX** with citation lists preserved.
- **Security & Persistence** — PBKDF2-HMAC-SHA256 auth, ownership enforcement, restricted CORS, prompt-injection boundaries, retained original files, and restart-safe SQLite WAL persistence (zero pickle).

---

## System Architecture

```mermaid
flowchart LR
  User["Browser (React 18 + Vite)"] -->|REST + SSE + XHR| API["FastAPI Backend (backend/app/)"]
  API --> Auth["Auth & Ownership (PBKDF2 + Hashed Tokens)"]
  API --> Ingest["Page-Aware Ingestion (PDF/DOCX/TXT/MD)"]
  Ingest --> Store[("SQLite WAL + DATA_DIR/uploads/")]
  API --> RAG["Hybrid Retriever (BM25 + Semantic + RRF)"]
  Store --> RAG
  RAG --> Prompts["Prompt Builder (Injection Guard + Citations)"]
  Prompts --> LLM["Groq API (GPT-OSS 120B / 20B)"]
  API --> Web["DuckDuckGo Optional Search"]
  API --> Export["Export Service (MD / TXT / CSV / PDF / DOCX)"]
```

---

## Public Demo

- [Application](https://documind-ai-beige.vercel.app/)
- [API health](https://documind-ai-jr89.onrender.com/health) and [API reference](https://documind-ai-jr89.onrender.com/docs)

The Render Free backend can take time to wake up. Its temporary storage may reset on restart or redeploy, including accounts, documents, sessions, and artifacts.

## Quick Start

### Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate      # Windows (or source .venv/bin/activate on macOS/Linux)
pip install -r requirements.txt
cp .env.example .env        # Set GROQ_API_KEY from https://console.groq.com
uvicorn main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
cp .env.example .env.local  # VITE_API_URL=http://localhost:8000
npm run dev
```

Or launch both with Docker Compose:
```bash
docker compose up --build
```

- Frontend: `http://localhost:3000`
- Backend API & Swagger Docs: `http://localhost:8000/docs`

---

## Documentation Index

- [Current State Audit](docs/CURRENT_STATE_AUDIT.md)
- [Implementation Plan](docs/IMPLEMENTATION_PLAN.md)
- [Feature Traceability](docs/FEATURE_TRACEABILITY.md)
- [Architecture & Diagrams](docs/ARCHITECTURE.md)
- [API Reference](docs/API_REFERENCE.md)
- [RAG Pipeline](docs/RAG_PIPELINE.md)
- [Security & Privacy](docs/SECURITY_AND_PRIVACY.md)
- [Deployment Guide](docs/DEPLOYMENT_GUIDE.md)
- [Evaluation Report](docs/EVALUATION_REPORT.md)
- [QA Report](docs/QA_REPORT.md)
- [Known Limitations](docs/KNOWN_LIMITATIONS.md)
- [Release Notes v3.0.0](docs/RELEASE_NOTES_v3.0.0.md)
- [AI Disclosure](docs/AI_DISCLOSURE.md)
- [Project Status](docs/PROJECT_STATUS.md)

---

## Author

**Om Kiran Kadam**  
B.Tech — Artificial Intelligence & Data Science, Sanjivani University  
GitHub: [github.com/Omkadam01/DocuMind-AI](https://github.com/Omkadam01/DocuMind-AI)

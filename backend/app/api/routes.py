"""FastAPI application factory and v3.0.0 REST + SSE routes."""

from __future__ import annotations

import json
import re
from contextlib import aclosing
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import Depends, FastAPI, File, HTTPException, Query, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field

from app.core.config import Settings, get_settings
from app.core.database import Database, utc_now_iso
from app.core.logging import logger
from app.rag.prompts import audit_citations, build_chat_messages, extract_page_refs
from app.rag.retrieval import HybridRetriever
from app.repositories.workspace import WorkspaceRepository
from app.security.auth import AuthService, AuthenticatedUser, extract_bearer_token, require_user
from app.security.rate_limit import RateLimiter, client_identifier
from app.security.validation import ensure_within_dir
from app.services.demo import build_sample_pdf_files
from app.services.export import export_csv, export_docx, export_markdown, export_pdf, export_text
from app.services.llm import LLMService, LLMUnavailableError
from app.services.research import run_research_task
from app.services.study import generate_study_material
from app.services.web_search import web_search


# ── Request Models ────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    email: str
    password: str
    display_name: str = ""


class LoginRequest(BaseModel):
    email: str
    password: str


class GuestRequest(BaseModel):
    display_name: str = "Guest Researcher"


class SessionCreateRequest(BaseModel):
    name: Optional[str] = "New Workspace"
    group_name: Optional[str] = ""
    chat_mode: Optional[str] = "document"


class SessionUpdateRequest(BaseModel):
    name: Optional[str] = None
    group_name: Optional[str] = None
    pinned: Optional[bool] = None
    archived: Optional[bool] = None
    chat_mode: Optional[str] = None


class RenameSessionRequest(BaseModel):
    name: str


class DocumentUpdateRequest(BaseModel):
    display_name: Optional[str] = None
    tags: Optional[List[str]] = None
    collection_name: Optional[str] = None


class QuestionRequest(BaseModel):
    session_id: str
    question: str = Field(min_length=1, max_length=6000)
    search_mode: str = "all"
    selected_pdf: Optional[str] = None
    selected_doc_ids: Optional[List[str]] = None
    chat_mode: str = "document"
    use_web_search: bool = False
    model: Optional[str] = None
    top_k: Optional[int] = Field(default=None, ge=1, le=20)
    chat_history: list = Field(default_factory=list)


class ResearchRequest(BaseModel):
    session_id: str
    task: str = "summary"
    document_ids: Optional[List[str]] = None
    custom_focus: str = ""
    model: Optional[str] = None
    save_artifact: bool = True


class StudyRequest(BaseModel):
    session_id: str
    mode: str = "flashcards"
    document_ids: Optional[List[str]] = None
    difficulty: str = "intermediate"
    count: int = Field(default=6, ge=2, le=12)
    topic: str = ""
    model: Optional[str] = None
    save_artifact: bool = True


class ArtifactCreateRequest(BaseModel):
    session_id: str
    title: str
    artifact_type: str = "notes"
    content: str
    citations: Optional[list] = None
    source_doc_ids: Optional[list] = None


class ArtifactUpdateRequest(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None


def _sse_event(event: str, payload: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


def _suggest_follow_ups(chat_mode: str, has_docs: bool) -> List[str]:
    if not has_docs:
        return ["Explain the core concept step by step", "Give a practical example", "Summarize key takeaways"]
    if chat_mode == "comparative":
        return [
            "Which document provides stronger quantitative evidence?",
            "Highlight any contradictions across these sources",
            "Turn this comparison into a summary table",
        ]
    return [
        "What evidence supports the main conclusion?",
        "Are there any limitations or gaps mentioned?",
        "Create study flashcards from this topic",
    ]


def create_app(settings: Optional[Settings] = None) -> FastAPI:
    cfg = settings or get_settings()
    cfg.ensure_dirs()

    db = Database(cfg.db_path)
    auth_service = AuthService(db, token_ttl_hours=cfg.token_ttl_hours)
    repo = WorkspaceRepository(db, cfg.uploads_dir, chunk_size=cfg.chunk_size, chunk_overlap=cfg.chunk_overlap)
    retriever = HybridRetriever(embedding_model=cfg.embedding_model, embedding_backend=cfg.embedding_backend)
    llm = LLMService(
        api_key=cfg.groq_api_key,
        default_model=cfg.default_model,
        fallback_model=cfg.fallback_model,
        reasoning_effort=cfg.reasoning_effort,
    )
    limiter = RateLimiter()

    app = FastAPI(
        title=cfg.app_name,
        description="DocuMind AI v3.0.0 — Evidence-grounded document intelligence, hybrid RAG, SSE streaming, research & study studios.",
        version=cfg.app_version,
    )

    app.state.settings = cfg
    app.state.db = db
    app.state.auth_service = auth_service
    app.state.repo = repo
    app.state.retriever = retriever
    app.state.llm = llm
    app.state.limiter = limiter

    # Restricted, configurable CORS — never "*" with allow_credentials=True
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    # ── Health & Diagnostics ─────────────────────────────────────────────────

    @app.get("/")
    def root():
        return {
            "name": "DocuMind AI",
            "version": cfg.app_version,
            "status": "running",
            "docs": "/docs",
        }

    @app.get("/health")
    def health():
        return {
            "status": "healthy",
            "version": cfg.app_version,
            "llm_configured": llm.is_configured,
            "default_model": llm.default_model,
            "retrieval_backend": f"hybrid(bm25+{retriever.semantic_backend})",
            "storage_mode": "ephemeral" if str(cfg.data_dir).startswith("/tmp") else "persistent",
            "timestamp": utc_now_iso(),
        }

    @app.get("/ready")
    def readiness():
        try:
            with db.connect() as conn:
                conn.execute("SELECT 1").fetchone()
        except Exception as exc:
            raise HTTPException(status_code=503, detail="Database unavailable.") from exc
        diagnostics = app.state.llm.model_diagnostics()
        return {
            "ready": True,
            "database": "ok",
            "storage": cfg.data_dir.exists(),
            "llm_configured": diagnostics["llm_configured"],
            "llm_model_availability": diagnostics["llm_model_availability"],
            "llm_inference_status": diagnostics["llm_inference_status"],
        }

    @app.get("/models")
    def list_models():
        return app.state.llm.model_diagnostics()

    # ── Authentication & Isolated Workspaces ─────────────────────────────────

    @app.post("/auth/register")
    def register(req: RegisterRequest, request: Request):
        limiter.check(f"auth:{client_identifier(request)}", cfg.rate_limit_auth_rpm)
        return auth_service.register_user(req.email, req.password, req.display_name)

    @app.post("/auth/login")
    def login(req: LoginRequest, request: Request):
        limiter.check(f"auth:{client_identifier(request)}", cfg.rate_limit_auth_rpm)
        return auth_service.login_user(req.email, req.password)

    @app.post("/auth/guest")
    def create_guest(req: GuestRequest, request: Request):
        limiter.check(f"auth:{client_identifier(request)}", cfg.rate_limit_auth_rpm)
        return auth_service.create_guest_user(req.display_name, role="guest")

    @app.post("/auth/demo")
    def create_demo_workspace(request: Request):
        """
        Create an isolated demo user, workspace, and ingest original sample PDFs
        so recruiters and visitors can explore the real pipeline immediately.
        """
        limiter.check(f"auth:{client_identifier(request)}", cfg.rate_limit_auth_rpm)
        auth_payload = auth_service.create_guest_user("Demo Visitor", role="demo")
        owner_id = auth_payload["user"]["id"]
        session = repo.create_session(
            owner_id=owner_id,
            name="Sample Research Workspace",
            group_name="Demo",
            chat_mode="document",
            is_demo=True,
        )
        indexed_docs = []
        for fname, pdf_bytes in build_sample_pdf_files():
            doc = repo.ingest_file(
                session_id=session["id"],
                owner_id=owner_id,
                raw_filename=fname,
                content=pdf_bytes,
                max_file_size_mb=cfg.max_file_size_mb,
                max_pdf_pages=cfg.max_pdf_pages,
                max_docs_per_session=cfg.max_docs_per_session,
            )
            indexed_docs.append(doc)

        # Clearly labeled example message so visitors immediately see citation UX
        sample_pages = repo.get_pages_for_documents([d["id"] for d in indexed_docs], owner_id)
        sample_citations = []
        for idx, doc in enumerate(indexed_docs, start=1):
            pages = sample_pages.get(doc["id"], [])
            if pages:
                excerpt = pages[0]["text"][:320]
                sample_citations.append(
                    {
                        "id": f"C{idx}",
                        "kind": "document",
                        "document_id": doc["id"],
                        "filename": doc["display_name"],
                        "page_number": pages[0]["page_number"],
                        "snippet": excerpt + ("…" if len(pages[0]["text"]) > 320 else ""),
                        "full_text": pages[0]["text"][:900],
                    }
                )
        repo.save_message(
            session_id=session["id"],
            role="assistant",
            content=(
                "Welcome to your **isolated DocuMind AI sample workspace**.\n\n"
                "Two original sample PDFs have been genuinely parsed, chunked, and indexed into persistent storage:\n"
                "- **Hybrid RAG Architecture Brief** [C1]\n"
                "- **Grid-Scale Solar & Storage Economics** [C2]\n\n"
                "Click any citation pill (`[C1]`, `[C2]`) to inspect the exact source page in the **Evidence Inspector**, "
                "upload your own PDFs/DOCX/TXT/MD files, or open **Research Studio** and **Study Studio**."
            ),
            sources=[d["display_name"] for d in indexed_docs],
            citations=sample_citations,
            page_refs=extract_page_refs(sample_citations),
            retrieval_mode="demo-fixture",
            chat_mode="document",
            model="preloaded-sample-intro",
            evidence_status="sample",
            follow_ups=[
                "Compare the two sample documents",
                "Why does hybrid retrieval reduce missed acronyms?",
                "What risks are noted for solar and battery storage?",
            ],
        )
        return {**auth_payload, "session": session, "documents": indexed_docs}

    @app.get("/auth/me")
    def auth_me(user: AuthenticatedUser = Depends(require_user)):
        return {
            "id": user.id,
            "email": user.email,
            "display_name": user.display_name,
            "role": user.role,
            "is_guest": user.is_guest,
        }

    @app.post("/auth/logout")
    def logout(request: Request):
        token = extract_bearer_token(request)
        if token:
            auth_service.revoke_token(token)
        return {"ok": True}

    # ── Sessions ─────────────────────────────────────────────────────────────

    @app.post("/sessions/create")
    def create_session(req: SessionCreateRequest, user: AuthenticatedUser = Depends(require_user)):
        return repo.create_session(
            owner_id=user.id,
            name=req.name or "New Workspace",
            group_name=req.group_name or "",
            chat_mode=req.chat_mode or "document",
        )

    @app.get("/sessions")
    def list_sessions(
        include_archived: bool = Query(default=False),
        user: AuthenticatedUser = Depends(require_user),
    ):
        return repo.list_sessions(user.id, include_archived=include_archived)

    @app.patch("/sessions/{session_id}")
    def update_session(session_id: str, req: SessionUpdateRequest, user: AuthenticatedUser = Depends(require_user)):
        return repo.update_session(
            session_id=session_id,
            owner_id=user.id,
            name=req.name,
            group_name=req.group_name,
            pinned=req.pinned,
            archived=req.archived,
            chat_mode=req.chat_mode,
        )

    @app.patch("/sessions/{session_id}/rename")
    def rename_session(session_id: str, req: RenameSessionRequest, user: AuthenticatedUser = Depends(require_user)):
        updated = repo.update_session(session_id=session_id, owner_id=user.id, name=req.name)
        return {"session_id": updated["id"], "name": updated["name"]}

    @app.delete("/sessions/{session_id}")
    def delete_session(session_id: str, user: AuthenticatedUser = Depends(require_user)):
        repo.delete_session(session_id, user.id)
        return {"deleted": session_id}

    @app.get("/sessions/{session_id}/messages")
    def get_messages(session_id: str, user: AuthenticatedUser = Depends(require_user)):
        return repo.get_messages(session_id, user.id)

    # ── Documents ────────────────────────────────────────────────────────────

    @app.post("/sessions/{session_id}/upload")
    async def upload_documents(
        session_id: str,
        request: Request,
        files: List[UploadFile] = File(...),
        user: AuthenticatedUser = Depends(require_user),
    ):
        limiter.check(f"upload:{client_identifier(request, user.id)}", cfg.rate_limit_upload_rpm)
        repo.get_owned_session(session_id, user.id)
        if len(files) > cfg.max_files_per_upload:
            raise HTTPException(
                status_code=400,
                detail=f"You can upload at most {cfg.max_files_per_upload} files at once.",
            )

        indexed = []
        total_chunks = 0
        for f in files:
            content = await f.read()
            doc = repo.ingest_file(
                session_id=session_id,
                owner_id=user.id,
                raw_filename=f.filename or "document.pdf",
                content=content,
                max_file_size_mb=cfg.max_file_size_mb,
                max_pdf_pages=cfg.max_pdf_pages,
                max_docs_per_session=cfg.max_docs_per_session,
            )
            indexed.append(doc)
            total_chunks += doc.get("chunks", 0)
        return {"indexed": indexed, "total_chunks": total_chunks}

    @app.get("/sessions/{session_id}/documents")
    def list_documents(session_id: str, user: AuthenticatedUser = Depends(require_user)):
        return repo.list_documents(session_id, user.id)

    @app.patch("/documents/{document_id}")
    def update_document(document_id: str, req: DocumentUpdateRequest, user: AuthenticatedUser = Depends(require_user)):
        return repo.update_document(
            document_id=document_id,
            owner_id=user.id,
            display_name=req.display_name,
            tags=req.tags,
            collection_name=req.collection_name,
        )

    @app.delete("/documents/{document_id}")
    def delete_document(document_id: str, user: AuthenticatedUser = Depends(require_user)):
        repo.delete_document(document_id, user.id)
        return {"deleted": document_id}

    @app.post("/documents/{document_id}/reindex")
    def reindex_document(document_id: str, user: AuthenticatedUser = Depends(require_user)):
        return repo.reindex_document(document_id, user.id, max_pdf_pages=cfg.max_pdf_pages)

    @app.get("/documents/{document_id}/pages")
    def get_document_pages(document_id: str, user: AuthenticatedUser = Depends(require_user)):
        doc = repo.get_owned_document(document_id, user.id)
        pages = repo.get_document_pages(document_id, user.id)
        return {
            "document_id": document_id,
            "filename": doc["display_name"],
            "page_count": doc["page_count"],
            "mime_type": doc["mime_type"],
            "pages": pages,
        }

    @app.get("/documents/{document_id}/file")
    def download_document_file(document_id: str, user: AuthenticatedUser = Depends(require_user)):
        doc = repo.get_owned_document(document_id, user.id)
        path = ensure_within_dir(cfg.uploads_dir, Path(doc["storage_path"]))
        if not path.exists():
            raise HTTPException(status_code=404, detail="Stored file not found.")
        return FileResponse(
            path=str(path),
            media_type=doc["mime_type"],
            filename=doc["display_name"],
            headers={"Content-Disposition": f'inline; filename="{doc["display_name"]}"'},
        )

    # ── Grounded QA & True SSE Streaming ─────────────────────────────────────

    def _prepare_qa(req: QuestionRequest, user: AuthenticatedUser):
        repo.get_owned_session(req.session_id, user.id)
        docs = repo.list_documents(req.session_id, user.id)
        chunks = repo.load_session_chunks(req.session_id, user.id)
        chat_mode = req.chat_mode if req.chat_mode in ("document", "general", "web", "comparative", "research") else "document"
        pipeline_events = []

        # Decide document scope
        selected_ids: Optional[List[str]] = None
        if req.selected_doc_ids:
            selected_ids = req.selected_doc_ids
        elif req.search_mode == "single" and req.selected_pdf:
            matched = [d["id"] for d in docs if d["display_name"] == req.selected_pdf or d["id"] == req.selected_pdf]
            if matched:
                selected_ids = matched

        scored_chunks = []
        retrieval_mode = "general-ai"
        if chat_mode != "general" and chunks:
            top_k = req.top_k or cfg.default_top_k
            if chat_mode in ("comparative", "research"):
                top_k = max(top_k, 10)
            scored_chunks = retriever.search(
                chunks=chunks,
                query=req.question,
                top_k=top_k,
                document_ids=selected_ids,
                balanced=(selected_ids is None),
            )
            retrieval_mode = f"hybrid-rrf({len(scored_chunks)} chunks)"
            pipeline_events.append(
                {"stage": "retrieve", "label": f"Retrieved {len(scored_chunks)} passages across {len({s.chunk.document_id for s in scored_chunks})} source(s)"}
            )
        elif chat_mode == "document" and not chunks:
            # No documents uploaded — allow clear graceful guidance instead of opaque 400
            pipeline_events.append({"stage": "retrieve", "label": "No documents indexed in this workspace"})

        web_results = []
        if req.use_web_search or chat_mode == "web":
            web_results = web_search(req.question, max_results=4)
            pipeline_events.append(
                {"stage": "web", "label": f"Gathered {len(web_results)} web result(s)"}
            )

        messages, citations = build_chat_messages(
            question=req.question,
            chat_mode=chat_mode,
            scored_chunks=scored_chunks,
            web_results=web_results,
            chat_history=req.chat_history,
            doc_names=[d["display_name"] for d in docs],
            max_context_chars=cfg.max_context_chars,
        )
        page_refs = extract_page_refs(citations)
        sources = sorted({c["filename"] for c in citations if c.get("kind") == "document"})
        evidence_status = (
            "grounded" if scored_chunks else ("web-assisted" if web_results else ("general" if chat_mode == "general" else "insufficient"))
        )
        return {
            "messages": messages,
            "citations": citations,
            "page_refs": page_refs,
            "sources": sources,
            "web_results": web_results,
            "retrieval_mode": retrieval_mode,
            "chat_mode": chat_mode,
            "pipeline_events": pipeline_events,
            "evidence_status": evidence_status,
            "has_docs": bool(docs),
            "follow_ups": _suggest_follow_ups(chat_mode, bool(docs)),
        }

    @app.post("/ask")
    def ask_question(req: QuestionRequest, request: Request, user: AuthenticatedUser = Depends(require_user)):
        limiter.check(f"chat:{client_identifier(request, user.id)}", cfg.rate_limit_chat_rpm)
        ctx = _prepare_qa(req, user)

        if ctx["chat_mode"] == "document" and not ctx["has_docs"] and not ctx["web_results"]:
            answer = (
                "No documents are indexed in this workspace yet. Upload PDF, DOCX, TXT, or Markdown files "
                "from the **Documents** panel, or switch to **General AI** mode to ask general questions."
            )
            repo.save_message(req.session_id, "user", req.question, chat_mode=ctx["chat_mode"])
            repo.save_message(
                req.session_id,
                "assistant",
                answer,
                retrieval_mode="none",
                chat_mode=ctx["chat_mode"],
                model="system-guidance",
                pipeline_events=ctx["pipeline_events"],
                evidence_status="insufficient",
                follow_ups=ctx["follow_ups"],
            )
            return {
                "answer": answer,
                "sources": [],
                "citations": [],
                "page_refs": {},
                "web_results": [],
                "retrieval_mode": "none",
                "chat_mode": ctx["chat_mode"],
                "model": "system-guidance",
                "pipeline_events": ctx["pipeline_events"],
                "evidence_status": "insufficient",
                "follow_ups": ctx["follow_ups"],
                "timestamp": utc_now_iso(),
            }

        try:
            result = request.app.state.llm.complete(ctx["messages"], model=req.model)
        except LLMUnavailableError as exc:
            raise HTTPException(status_code=exc.status_code, detail=str(exc)) from None
        answer = result.content

        repo.save_message(req.session_id, "user", req.question, chat_mode=ctx["chat_mode"])
        repo.save_message(
            req.session_id,
            "assistant",
            answer,
            sources=ctx["sources"],
            citations=ctx["citations"],
            page_refs=ctx["page_refs"],
            web_results=ctx["web_results"],
            retrieval_mode=ctx["retrieval_mode"],
            chat_mode=ctx["chat_mode"],
            model=result.model,
            pipeline_events=ctx["pipeline_events"],
            follow_ups=ctx["follow_ups"],
            evidence_status=ctx["evidence_status"],
        )
        citation_audit = audit_citations(answer, ctx["citations"])
        return {
            "answer": answer,
            "sources": ctx["sources"],
            "citations": ctx["citations"],
            "citation_audit": citation_audit,
            "page_refs": ctx["page_refs"],
            "web_results": ctx["web_results"],
            "retrieval_mode": ctx["retrieval_mode"],
            "chat_mode": ctx["chat_mode"],
            "model": result.model,
            "pipeline_events": ctx["pipeline_events"],
            "evidence_status": ctx["evidence_status"],
            "follow_ups": ctx["follow_ups"],
            "timestamp": utc_now_iso(),
        }

    @app.post("/ask/stream")
    def ask_question_stream(req: QuestionRequest, request: Request, user: AuthenticatedUser = Depends(require_user)):
        limiter.check(f"chat:{client_identifier(request, user.id)}", cfg.rate_limit_chat_rpm)
        ctx = _prepare_qa(req, user)

        async def event_generator():
            for ev in ctx["pipeline_events"]:
                yield _sse_event("status", ev)

            yield _sse_event(
                "citations",
                {
                    "citations": ctx["citations"],
                    "sources": ctx["sources"],
                    "page_refs": ctx["page_refs"],
                    "web_results": ctx["web_results"],
                    "retrieval_mode": ctx["retrieval_mode"],
                    "evidence_status": ctx["evidence_status"],
                },
            )

            repo.save_message(req.session_id, "user", req.question, chat_mode=ctx["chat_mode"])

            if ctx["chat_mode"] == "document" and not ctx["has_docs"] and not ctx["web_results"]:
                guidance = (
                    "No documents are indexed in this workspace yet. Upload PDF, DOCX, TXT, or Markdown files "
                    "from the **Documents** panel, or switch to **General AI** mode to ask general questions."
                )
                yield _sse_event("token", {"text": guidance})
                repo.save_message(
                    req.session_id,
                    "assistant",
                    guidance,
                    retrieval_mode="none",
                    chat_mode=ctx["chat_mode"],
                    model="system-guidance",
                    pipeline_events=ctx["pipeline_events"],
                    evidence_status="insufficient",
                    follow_ups=ctx["follow_ups"],
                )
                yield _sse_event(
                    "done",
                    {
                        "model": "system-guidance",
                        "follow_ups": ctx["follow_ups"],
                        "timestamp": utc_now_iso(),
                    },
                )
                return

            yield _sse_event("status", {"stage": "generate", "label": "Waiting for a live AI response"})

            full_parts: List[str] = []
            actual_model = None
            try:
                async with aclosing(request.app.state.llm.stream(ctx["messages"], model=req.model)) as stream:
                    async for part in stream:
                        if not full_parts:
                            actual_model = part.model
                            yield _sse_event("status", {
                                "stage": "generate", "label": f"Generating with {actual_model}", "model": actual_model,
                            })
                        full_parts.append(part.content)
                        yield _sse_event("token", {"text": part.content})
            except LLMUnavailableError as exc:
                yield _sse_event("error", {"detail": str(exc), "status_code": exc.status_code})
                return

            full_answer = "".join(full_parts)
            if full_answer:
                repo.save_message(
                    req.session_id,
                    "assistant",
                    full_answer,
                    sources=ctx["sources"],
                    citations=ctx["citations"],
                    page_refs=ctx["page_refs"],
                    web_results=ctx["web_results"],
                    retrieval_mode=ctx["retrieval_mode"],
                    chat_mode=ctx["chat_mode"],
                    model=actual_model,
                    pipeline_events=ctx["pipeline_events"],
                    follow_ups=ctx["follow_ups"],
                    evidence_status=ctx["evidence_status"],
                )
            yield _sse_event(
                "done",
                {
                    "model": actual_model,
                    "citation_audit": audit_citations(full_answer, ctx["citations"]),
                    "follow_ups": ctx["follow_ups"],
                    "timestamp": utc_now_iso(),
                },
            )

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    # ── Research Studio ──────────────────────────────────────────────────────

    @app.post("/research/run")
    def research_run(req: ResearchRequest, request: Request, user: AuthenticatedUser = Depends(require_user)):
        limiter.check(f"chat:{client_identifier(request, user.id)}", cfg.rate_limit_chat_rpm)
        all_docs = repo.list_documents(req.session_id, user.id)
        if not all_docs:
            raise HTTPException(status_code=400, detail="Upload at least one document to run Research Studio.")
        selected = (
            [d for d in all_docs if d["id"] in set(req.document_ids)]
            if req.document_ids
            else all_docs
        )
        if not selected:
            raise HTTPException(status_code=400, detail="No matching documents found.")
        pages_by_doc = repo.get_pages_for_documents([d["id"] for d in selected], user.id)
        try:
            result = run_research_task(
                llm=request.app.state.llm,
                task=req.task,
                documents=selected,
                pages_by_doc=pages_by_doc,
                custom_focus=req.custom_focus,
                model=req.model,
            )
        except LLMUnavailableError as exc:
            raise HTTPException(status_code=exc.status_code, detail=str(exc)) from None

        artifact = None
        if req.save_artifact and result.get("content"):
            title_map = {
                "summary": "Executive Summary",
                "compare": "Cross-Document Comparison",
                "findings": "Key Findings",
                "contradictions": "Contradictions & Tensions",
                "methodology": "Methodology Extraction",
                "gaps": "Research Gaps",
                "table": "Structured Table Extraction",
            }
            artifact = repo.create_artifact(
                session_id=req.session_id,
                owner_id=user.id,
                title=f"{title_map.get(result['task'], 'Research Report')} ({len(selected)} docs)",
                artifact_type=result["task"] if result["task"] in ("summary", "table") else "report",
                content=result["content"],
                citations=result["citations"],
                source_doc_ids=[d["id"] for d in selected],
            )
        return {**result, "artifact": artifact}

    # ── Study Studio ─────────────────────────────────────────────────────────

    @app.post("/study/generate")
    def study_generate(req: StudyRequest, request: Request, user: AuthenticatedUser = Depends(require_user)):
        limiter.check(f"chat:{client_identifier(request, user.id)}", cfg.rate_limit_chat_rpm)
        all_docs = repo.list_documents(req.session_id, user.id)
        selected = (
            [d for d in all_docs if d["id"] in set(req.document_ids)]
            if req.document_ids
            else all_docs
        )
        pages_by_doc = repo.get_pages_for_documents([d["id"] for d in selected], user.id) if selected else {}
        try:
            result = generate_study_material(
                llm=request.app.state.llm,
                mode=req.mode,
                documents=selected,
                pages_by_doc=pages_by_doc,
                difficulty=req.difficulty,
                count=req.count,
                topic=req.topic,
                model=req.model,
            )
        except LLMUnavailableError as exc:
            raise HTTPException(status_code=exc.status_code, detail=str(exc)) from None

        artifact = None
        if req.save_artifact:
            artifact = repo.create_artifact(
                session_id=req.session_id,
                owner_id=user.id,
                title=f"Study {result['mode'].title()} ({req.difficulty})",
                artifact_type="study_set",
                content=result["content"],
                structured_data={"items": result["items"], "mode": result["mode"], "difficulty": result["difficulty"]},
                citations=result["citations"],
                source_doc_ids=[d["id"] for d in selected],
            )
        return {**result, "artifact": artifact}

    # ── Artifacts & Real Exports ─────────────────────────────────────────────

    @app.get("/sessions/{session_id}/artifacts")
    def list_artifacts(session_id: str, user: AuthenticatedUser = Depends(require_user)):
        return repo.list_artifacts(session_id, user.id)

    @app.post("/artifacts")
    def create_artifact(req: ArtifactCreateRequest, user: AuthenticatedUser = Depends(require_user)):
        return repo.create_artifact(
            session_id=req.session_id,
            owner_id=user.id,
            title=req.title,
            artifact_type=req.artifact_type,
            content=req.content,
            citations=req.citations,
            source_doc_ids=req.source_doc_ids,
        )

    @app.patch("/artifacts/{artifact_id}")
    def update_artifact(artifact_id: str, req: ArtifactUpdateRequest, user: AuthenticatedUser = Depends(require_user)):
        return repo.update_artifact(artifact_id, user.id, title=req.title, content=req.content)

    @app.delete("/artifacts/{artifact_id}")
    def delete_artifact(artifact_id: str, user: AuthenticatedUser = Depends(require_user)):
        repo.delete_artifact(artifact_id, user.id)
        return {"deleted": artifact_id}

    @app.get("/artifacts/{artifact_id}/export")
    def export_artifact(
        artifact_id: str,
        fmt: str = Query(default="md", alias="format"),
        user: AuthenticatedUser = Depends(require_user),
    ):
        art = repo.get_artifact(artifact_id, user.id)
        safe_stem = re.sub(r"[^A-Za-z0-9_-]+", "_", art["title"]).strip("_") or "documind_artifact"
        fmt_lower = fmt.lower()
        if fmt_lower in ("md", "markdown"):
            data = export_markdown(art["title"], art["content"], art["citations"])
            media_type, ext = "text/markdown; charset=utf-8", "md"
        elif fmt_lower in ("txt", "text"):
            data = export_text(art["title"], art["content"], art["citations"])
            media_type, ext = "text/plain; charset=utf-8", "txt"
        elif fmt_lower == "csv":
            data = export_csv(art["title"], art["content"], art["citations"])
            media_type, ext = "text/csv; charset=utf-8", "csv"
        elif fmt_lower == "pdf":
            data = export_pdf(art["title"], art["content"], art["citations"])
            media_type, ext = "application/pdf", "pdf"
        elif fmt_lower == "docx":
            data = export_docx(art["title"], art["content"], art["citations"])
            media_type, ext = (
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                "docx",
            )
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported export format '{fmt}'. Use md, txt, csv, pdf, or docx.")

        return Response(
            content=data,
            media_type=media_type,
            headers={"Content-Disposition": f'attachment; filename="{safe_stem}.{ext}"'},
        )

    return app

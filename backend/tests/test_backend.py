"""Comprehensive deterministic pytest suite for DocuMind AI v3.0.0."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path
from typing import AsyncIterator, Dict, List, Optional

import pytest
from fastapi.testclient import TestClient

from app.api.routes import create_app
from app.core.config import GROQ_MODELS, Settings
from app.services.export import generate_simple_pdf
from app.services.llm import LLMOutput, LLMService


class FakeLLM(LLMService):
    """Deterministic test double for isolated unit/integration tests."""

    def __init__(self):
        super().__init__(api_key="test-fake-key")

    @property
    def is_configured(self) -> bool:
        return True

    def model_diagnostics(self):
        return {
            "default_model": self.default_model,
            "llm_configured": True,
            "llm_model_availability": "available",
            "llm_inference_status": "unverified",
            "models": list(GROQ_MODELS),
        }

    def complete(self, messages: List[Dict[str, str]], model: Optional[str] = None, temperature: float = 0.25, max_tokens: int = 1800) -> LLMOutput:
        chosen = model or self.default_model
        sys_msg = messages[0]["content"] if messages else ""
        if "JSON array" in sys_msg and "front" in sys_msg:
            return LLMOutput('[{"front": "What is RRF?", "back": "Reciprocal Rank Fusion combines ranked lists.", "citation": "C1"}]', chosen)
        if "JSON array" in sys_msg and "correct_index" in sys_msg:
            return LLMOutput('[{"question": "Which method fuses BM25 and dense search?", "options": ["RRF", "KNN", "PCA", "SVD"], "correct_index": 0, "explanation": "RRF combines ranks across retrievers.", "citation": "C1"}]', chosen)
        if "JSON array" in sys_msg and "definition" in sys_msg:
            return LLMOutput('[{"term": "BM25", "definition": "A probabilistic lexical ranking function.", "citation": "C1"}]', chosen)
        return LLMOutput("Based on the uploaded document, **hybrid retrieval** combines BM25 and semantic ranking using RRF [C1].", chosen)

    async def stream(self, messages: List[Dict[str, str]], model: Optional[str] = None, temperature: float = 0.25, max_tokens: int = 1800) -> AsyncIterator[LLMOutput]:
        for tok in ["Hybrid ", "retrieval ", "uses ", "RRF ", "[C1]."]:
            yield LLMOutput(tok, model or self.default_model)


@pytest.fixture()
def tmp_settings(tmp_path: Path) -> Settings:
    return Settings(
        data_dir=tmp_path / "data",
        groq_api_key="test-fake-key",
        embedding_backend="tfidf",
        cors_origins=["http://localhost:3000"],
        secret_key="test-secret-key",
    )


@pytest.fixture()
def client(tmp_settings: Settings) -> TestClient:
    app = create_app(tmp_settings)
    app.state.llm = FakeLLM()
    return TestClient(app)


def _auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _make_docx(text: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "word/document.xml",
            f'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            f'<w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>',
        )
    return buf.getvalue()


def test_health_and_readiness(client: TestClient):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "healthy"
    assert body["version"] == "3.0.0"

    r2 = client.get("/ready")
    assert r2.status_code == 200
    assert r2.json()["ready"] is True


def test_auth_and_cross_user_isolation(client: TestClient):
    # Unauthenticated access blocked
    assert client.get("/sessions").status_code == 401

    # Register two distinct users
    u1 = client.post("/auth/register", json={"email": "alice@example.com", "password": "Password123!", "display_name": "Alice"})
    assert u1.status_code == 200
    t1 = u1.json()["token"]

    u2 = client.post("/auth/register", json={"email": "bob@example.com", "password": "Password456!", "display_name": "Bob"})
    assert u2.status_code == 200
    t2 = u2.json()["token"]

    # Duplicate email rejected
    assert client.post("/auth/register", json={"email": "alice@example.com", "password": "Password123!"}).status_code == 409

    # Alice creates a session and uploads a document
    s1 = client.post("/sessions/create", json={"name": "Alice Secret Research"}, headers=_auth_header(t1)).json()
    pdf_bytes = generate_simple_pdf("Alice Report", "Confidential RRF architecture analysis on page one.")
    up = client.post(
        f"/sessions/{s1['id']}/upload",
        files=[("files", ("alice_report.pdf", pdf_bytes, "application/pdf"))],
        headers=_auth_header(t1),
    )
    assert up.status_code == 200
    doc_id = up.json()["indexed"][0]["id"]

    # Bob CANNOT list, read, rename, delete, or access Alice's session or document
    assert client.get("/sessions", headers=_auth_header(t2)).json() == []
    assert client.get(f"/sessions/{s1['id']}/messages", headers=_auth_header(t2)).status_code == 404
    assert client.get(f"/sessions/{s1['id']}/documents", headers=_auth_header(t2)).status_code == 404
    assert client.patch(f"/sessions/{s1['id']}/rename", json={"name": "Hacked"}, headers=_auth_header(t2)).status_code == 404
    assert client.delete(f"/sessions/{s1['id']}", headers=_auth_header(t2)).status_code == 404
    assert client.get(f"/documents/{doc_id}/pages", headers=_auth_header(t2)).status_code == 404
    assert client.get(f"/documents/{doc_id}/file", headers=_auth_header(t2)).status_code == 404
    assert client.delete(f"/documents/{doc_id}", headers=_auth_header(t2)).status_code == 404


def test_upload_validation_and_multi_format_dedup(client: TestClient):
    tok = client.post("/auth/guest", json={"display_name": "Tester"}).json()["token"]
    sess = client.post("/sessions/create", json={"name": "Ingest Test"}, headers=_auth_header(tok)).json()

    # Reject invalid extension
    bad = client.post(
        f"/sessions/{sess['id']}/upload",
        files=[("files", ("malware.exe", b"MZ\x90\x00", "application/octet-stream"))],
        headers=_auth_header(tok),
    )
    assert bad.status_code == 400

    # Reject fake PDF magic bytes
    fake_pdf = client.post(
        f"/sessions/{sess['id']}/upload",
        files=[("files", ("fake.pdf", b"not a real pdf", "application/pdf"))],
        headers=_auth_header(tok),
    )
    assert fake_pdf.status_code == 400

    # Accept valid PDF, DOCX, TXT, MD
    pdf_bytes = generate_simple_pdf("RAG Paper", "Page one discusses BM25 and Reciprocal Rank Fusion.")
    up_pdf = client.post(
        f"/sessions/{sess['id']}/upload",
        files=[("files", ("rag.pdf", pdf_bytes, "application/pdf"))],
        headers=_auth_header(tok),
    )
    assert up_pdf.status_code == 200
    assert up_pdf.json()["indexed"][0]["duplicate"] is False

    # Upload identical PDF again -> deduplicated by SHA-256
    up_dup = client.post(
        f"/sessions/{sess['id']}/upload",
        files=[("files", ("rag_copy.pdf", pdf_bytes, "application/pdf"))],
        headers=_auth_header(tok),
    )
    assert up_dup.status_code == 200
    assert up_dup.json()["indexed"][0]["duplicate"] is True

    # DOCX
    up_docx = client.post(
        f"/sessions/{sess['id']}/upload",
        files=[("files", ("notes.docx", _make_docx("DOCX paragraph about vector indexing and citations."), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"))],
        headers=_auth_header(tok),
    )
    assert up_docx.status_code == 200

    # Markdown
    up_md = client.post(
        f"/sessions/{sess['id']}/upload",
        files=[("files", ("guide.md", b"# Guide\nHybrid search combines BM25 and dense vectors.", "text/markdown"))],
        headers=_auth_header(tok),
    )
    assert up_md.status_code == 200

    docs = client.get(f"/sessions/{sess['id']}/documents", headers=_auth_header(tok)).json()
    assert len(docs) == 3


def test_persistence_across_restart(tmp_settings: Settings):
    # First app instance
    app1 = create_app(tmp_settings)
    app1.state.llm = FakeLLM()
    c1 = TestClient(app1)

    auth = c1.post("/auth/register", json={"email": "persist@example.com", "password": "Password123!"}).json()
    tok = auth["token"]
    sess = c1.post("/sessions/create", json={"name": "Restart Test"}, headers=_auth_header(tok)).json()
    pdf_bytes = generate_simple_pdf("Solar Economics", "LFP battery round-trip efficiency is 86% in this model.")
    up = c1.post(
        f"/sessions/{sess['id']}/upload",
        files=[("files", ("solar.pdf", pdf_bytes, "application/pdf"))],
        headers=_auth_header(tok),
    )
    assert up.status_code == 200
    doc_id = up.json()["indexed"][0]["id"]

    # Simulate complete server restart: brand new app instance reading same DATA_DIR
    app2 = create_app(tmp_settings)
    app2.state.llm = FakeLLM()
    c2 = TestClient(app2)

    docs = c2.get(f"/sessions/{sess['id']}/documents", headers=_auth_header(tok)).json()
    assert len(docs) == 1
    assert docs[0]["id"] == doc_id

    # Ask question after restart -> still retrieves real chunks and citations!
    ans = c2.post(
        "/ask",
        json={"session_id": sess["id"], "question": "What is the round-trip efficiency?"},
        headers=_auth_header(tok),
    )
    assert ans.status_code == 200
    data = ans.json()
    assert len(data["citations"]) >= 1
    assert data["citations"][0]["filename"] == "solar.pdf"
    assert data["citations"][0]["page_number"] == 1

    # Reindex from retained original file still works after restart
    reidx = c2.post(f"/documents/{doc_id}/reindex", headers=_auth_header(tok))
    assert reidx.status_code == 200
    assert reidx.json()["status"] == "ready"


def test_sse_streaming_and_general_mode(client: TestClient):
    tok = client.post("/auth/guest", json={}).json()["token"]
    sess = client.post("/sessions/create", json={"name": "Stream Test"}, headers=_auth_header(tok)).json()

    # General AI works even with zero uploaded documents
    r_gen = client.post(
        "/ask",
        json={"session_id": sess["id"], "question": "Explain BM25", "chat_mode": "general"},
        headers=_auth_header(tok),
    )
    assert r_gen.status_code == 200

    # Upload doc and stream SSE response
    pdf_bytes = generate_simple_pdf("Hybrid RAG", "Reciprocal Rank Fusion merges lexical and semantic rankings.")
    client.post(
        f"/sessions/{sess['id']}/upload",
        files=[("files", ("hybrid.pdf", pdf_bytes, "application/pdf"))],
        headers=_auth_header(tok),
    )
    with client.stream(
        "POST",
        "/ask/stream",
        json={"session_id": sess["id"], "question": "How does RRF work?", "chat_mode": "document"},
        headers=_auth_header(tok),
    ) as resp:
        assert resp.status_code == 200
        assert "text/event-stream" in resp.headers.get("content-type", "")
        raw = "".join(resp.iter_text())
        assert "event: status" in raw
        assert "event: citations" in raw
        assert "event: token" in raw
        assert "event: done" in raw


def test_demo_workspace_research_study_and_exports(client: TestClient):
    demo = client.post("/auth/demo")
    assert demo.status_code == 200
    d = demo.json()
    tok = d["token"]
    sid = d["session"]["id"]
    assert len(d["documents"]) == 2

    # Research Studio
    res = client.post(
        "/research/run",
        json={"session_id": sid, "task": "compare", "save_artifact": True},
        headers=_auth_header(tok),
    )
    assert res.status_code == 200
    art_id = res.json()["artifact"]["id"]

    # Study Studio (flashcards, quiz, definitions)
    for mode in ("flashcards", "quiz", "definitions"):
        st = client.post(
            "/study/generate",
            json={"session_id": sid, "mode": mode, "difficulty": "intermediate", "count": 4, "save_artifact": True},
            headers=_auth_header(tok),
        )
        assert st.status_code == 200
        assert isinstance(st.json()["items"], list)

    # Exports (MD, TXT, CSV, PDF, DOCX)
    for fmt, magic in [("md", b"#"), ("txt", b"="), ("csv", b""), ("pdf", b"%PDF-"), ("docx", b"PK\x03\x04")]:
        ex = client.get(f"/artifacts/{art_id}/export?format={fmt}", headers=_auth_header(tok))
        assert ex.status_code == 200
        assert len(ex.content) > 20
        if magic:
            assert magic in ex.content[:64]

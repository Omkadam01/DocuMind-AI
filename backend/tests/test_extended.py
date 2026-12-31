"""Extended backend tests: concurrency, session switching, deletion, failures, and rate limiting."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import AsyncIterator, Dict, List, Optional

import pytest
from fastapi.testclient import TestClient

from app.api.routes import create_app
from app.core.config import Settings
from app.rag.prompts import extract_page_refs
from app.services.export import generate_simple_pdf
from app.services.llm import LLMOutput, LLMService, LLMUnavailableError


class StubLLM(LLMService):
    def __init__(self, fail: bool = False):
        super().__init__(api_key="stub-key")
        self.fail = fail

    @property
    def is_configured(self) -> bool:
        return not self.fail

    def complete(self, messages: List[Dict[str, str]], model: Optional[str] = None, temperature: float = 0.25, max_tokens: int = 1800) -> LLMOutput:
        if self.fail:
            raise LLMUnavailableError("Provider temporarily unavailable")
        return LLMOutput("Stub grounded response [C1].", model or self.default_model)

    async def stream(self, messages: List[Dict[str, str]], model: Optional[str] = None, temperature: float = 0.25, max_tokens: int = 1800) -> AsyncIterator[LLMOutput]:
        if self.fail:
            raise LLMUnavailableError("Provider stream failure")
        yield LLMOutput("Stub ", model or self.default_model)
        yield LLMOutput("stream [C1].", model or self.default_model)


@pytest.fixture()
def app_factory(tmp_path: Path):
    def _build(rate_limit_chat_rpm: int = 30, fail_llm: bool = False):
        cfg = Settings(
            data_dir=tmp_path / f"d_{rate_limit_chat_rpm}_{fail_llm}",
            groq_api_key="stub-key",
            embedding_backend="tfidf",
            rate_limit_chat_rpm=rate_limit_chat_rpm,
            cors_origins=["http://localhost:3000"],
            secret_key="test-secret",
        )
        app = create_app(cfg)
        app.state.llm = StubLLM(fail=fail_llm)
        return TestClient(app)

    return _build


def _hdr(tok: str) -> dict:
    return {"Authorization": f"Bearer {tok}"}


def test_session_switching_pin_archive_and_document_deletion(app_factory):
    client = app_factory()
    tok = client.post("/auth/guest", json={}).json()["token"]
    s1 = client.post("/sessions/create", json={"name": "Alpha"}, headers=_hdr(tok)).json()
    s2 = client.post("/sessions/create", json={"name": "Beta"}, headers=_hdr(tok)).json()

    pdf = generate_simple_pdf("Alpha Doc", "Unique alpha token ZXQ-991.")
    up = client.post(
        f"/sessions/{s1['id']}/upload",
        files=[("files", ("alpha.pdf", pdf, "application/pdf"))],
        headers=_hdr(tok),
    ).json()
    doc_id = up["indexed"][0]["id"]

    # Pin s2 so it sorts before s1
    client.patch(f"/sessions/{s2['id']}", json={"pinned": True}, headers=_hdr(tok))
    listed = client.get("/sessions", headers=_hdr(tok)).json()
    assert listed[0]["id"] == s2["id"]
    assert listed[0]["pinned"] is True

    # Beta has 0 documents (strict session scoping)
    assert client.get(f"/sessions/{s2['id']}/documents", headers=_hdr(tok)).json() == []

    # Delete document from Alpha -> chunks & file gone
    assert client.delete(f"/documents/{doc_id}", headers=_hdr(tok)).status_code == 200
    assert client.get(f"/sessions/{s1['id']}/documents", headers=_hdr(tok)).json() == []
    assert client.get(f"/documents/{doc_id}/pages", headers=_hdr(tok)).status_code == 404

    # Archive s2 -> hidden by default, visible with include_archived=true
    client.patch(f"/sessions/{s2['id']}", json={"archived": True}, headers=_hdr(tok))
    ids_default = [s["id"] for s in client.get("/sessions", headers=_hdr(tok)).json()]
    ids_all = [s["id"] for s in client.get("/sessions?include_archived=true", headers=_hdr(tok)).json()]
    assert s2["id"] not in ids_default
    assert s2["id"] in ids_all


def test_concurrent_requests_and_citation_refs(app_factory):
    client = app_factory()
    tok = client.post("/auth/guest", json={}).json()["token"]
    s = client.post("/sessions/create", json={"name": "Concurrent"}, headers=_hdr(tok)).json()
    pdf = generate_simple_pdf("Concurrency Brief", "WAL mode supports concurrent readers alongside one writer.")
    client.post(
        f"/sessions/{s['id']}/upload",
        files=[("files", ("wal.pdf", pdf, "application/pdf"))],
        headers=_hdr(tok),
    )

    def _ask(i: int):
        r = client.post(
            "/ask",
            json={"session_id": s["id"], "question": f"How does WAL work? ({i})"},
            headers=_hdr(tok),
        )
        return r.status_code, r.json().get("citations", [])

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(_ask, range(6)))

    for code, cits in results:
        assert code == 200
        assert len(cits) >= 1
        assert cits[0]["filename"] == "wal.pdf"
        refs = extract_page_refs(cits)
        assert refs == {"wal.pdf": [1]}


def test_provider_failure_and_rate_limiting(app_factory):
    # Provider failure -> clean 503 (never fabricated text)
    fail_client = app_factory(fail_llm=True)
    tok = fail_client.post("/auth/guest", json={}).json()["token"]
    s = fail_client.post("/sessions/create", json={"name": "Fail"}, headers=_hdr(tok)).json()
    r = fail_client.post(
        "/ask",
        json={"session_id": s["id"], "question": "Hello", "chat_mode": "general"},
        headers=_hdr(tok),
    )
    assert r.status_code == 503

    # Rate limit -> 429 with Retry-After header
    rl_client = app_factory(rate_limit_chat_rpm=2)
    tok2 = rl_client.post("/auth/guest", json={}).json()["token"]
    s2 = rl_client.post("/sessions/create", json={"name": "RL"}, headers=_hdr(tok2)).json()
    assert rl_client.post("/ask", json={"session_id": s2["id"], "question": "1", "chat_mode": "general"}, headers=_hdr(tok2)).status_code == 200
    assert rl_client.post("/ask", json={"session_id": s2["id"], "question": "2", "chat_mode": "general"}, headers=_hdr(tok2)).status_code == 200
    r3 = rl_client.post("/ask", json={"session_id": s2["id"], "question": "3", "chat_mode": "general"}, headers=_hdr(tok2))
    assert r3.status_code == 429
    assert "Retry-After" in r3.headers


def test_logout_revokes_token_and_artifact_edit_export(app_factory):
    client = app_factory()
    tok = client.post("/auth/guest", json={}).json()["token"]
    s = client.post("/sessions/create", json={"name": "Art"}, headers=_hdr(tok)).json()

    art = client.post(
        "/artifacts",
        json={
            "session_id": s["id"],
            "title": "Initial Note",
            "artifact_type": "notes",
            "content": "| Metric | Value |\n| --- | --- |\n| MRR | 0.9167 |",
            "citations": [{"id": "C1", "kind": "document", "filename": "eval.pdf", "page_number": 1}],
        },
        headers=_hdr(tok),
    ).json()

    updated = client.patch(f"/artifacts/{art['id']}", json={"title": "Edited Report"}, headers=_hdr(tok)).json()
    assert updated["title"] == "Edited Report"

    csv_resp = client.get(f"/artifacts/{art['id']}/export?format=csv", headers=_hdr(tok))
    assert csv_resp.status_code == 200
    assert "MRR" in csv_resp.text and "0.9167" in csv_resp.text

    # Unsupported format rejected cleanly
    assert client.get(f"/artifacts/{art['id']}/export?format=exe", headers=_hdr(tok)).status_code == 400

    # Logout revokes bearer token immediately
    assert client.post("/auth/logout", headers=_hdr(tok)).status_code == 200
    assert client.get("/sessions", headers=_hdr(tok)).status_code == 401

"""GPT-OSS compatibility tests using the real SDK with a local HTTP transport."""

import asyncio
import json
from contextlib import aclosing

import httpx
import pytest
from fastapi.testclient import TestClient
from groq import AsyncGroq, Groq

from app.api.routes import create_app
from app.core.config import LIGHTWEIGHT_GROQ_MODEL as LIGHTWEIGHT
from app.core.config import PRIMARY_GROQ_MODEL as PRIMARY
from app.core.config import Settings
from app.rag.prompts import audit_citations
from app.services import llm

MESSAGES = [{"role": "user", "content": "Describe the test fixture."}]
LEGACY_MODEL = "llama-3.3-70b-versatile"
SECRET = "test-key-with-private-detail"


def test_audit_gpt_oss_corner_bracket_citations():
    assert audit_citations("Claim【C1】, repeat [C1], stray 【W9】.", [{"id": "C1"}]) == {
        "verified": ["C1"],
        "unsupported": ["W9"],
    }


@pytest.fixture
def provider(monkeypatch):
    def install(handler, **config):
        transport = httpx.MockTransport(handler)
        service = llm.LLMService(SECRET, **config)
        service._client = Groq(api_key=SECRET, http_client=httpx.Client(transport=transport), max_retries=0)
        monkeypatch.setattr(
            llm, "AsyncGroq",
            lambda **options: AsyncGroq(**options, http_client=httpx.AsyncClient(transport=transport)),
        )
        return service
    return install


def error(status, code):
    return httpx.Response(status, json={"error": {"code": code, "message": SECRET}})


def completion(model, content):
    return httpx.Response(200, json={
        "model": model,
        "choices": [{"message": {"role": "assistant", "content": content, "reasoning": SECRET}}],
    })


def stream_response(model, deltas, finished=True):
    chunks = [{"model": model, "choices": [{"delta": delta, "finish_reason": None}]} for delta in deltas]
    if finished:
        chunks.append({"model": model, "choices": [{"delta": {}, "finish_reason": "stop"}]})
        chunks.append({"model": model, "choices": []})
    payload = "".join(f"data: {json.dumps(chunk)}\n\n" for chunk in chunks) + "data: [DONE]\n\n"
    return httpx.Response(200, text=payload, headers={"Content-Type": "text/event-stream"})


def collect(service):
    async def consume():
        return [part async for part in service.stream(MESSAGES)]
    return asyncio.run(consume())


def test_catalog_intersects_groq_and_separates_inference(provider):
    requests = []

    def handler(request):
        requests.append(request.url.path)
        assert request.headers["Authorization"] == f"Bearer {SECRET}"
        if request.url.path.endswith("/models"):
            return httpx.Response(200, json={"data": [{"id": LIGHTWEIGHT}, {"id": LEGACY_MODEL}]})
        return completion(LIGHTWEIGHT, "Live answer.")

    service = provider(handler)
    catalog = service.model_diagnostics()
    assert catalog["llm_configured"]
    assert catalog["llm_inference_status"] == "unverified"
    assert catalog["default_model"] == LIGHTWEIGHT
    assert [model["id"] for model in catalog["models"]] == [LIGHTWEIGHT]
    service.complete(MESSAGES, model=LIGHTWEIGHT)
    assert service.model_diagnostics()["llm_inference_status"] == "available"
    assert sum(path.endswith("/models") for path in requests) == 1


@pytest.mark.parametrize("first_failure", ["access", "rate-limit", "timeout", "reasoning-only"])
def test_completion_parameters_legacy_migration_and_fallback(provider, first_failure):
    models = []

    def handler(request):
        params = json.loads(request.content)
        models.append(params["model"])
        assert params["max_completion_tokens"] == 1800
        assert params["reasoning_effort"] == "low"
        assert params["reasoning_format"] == "hidden"
        assert "max_tokens" not in params
        if params["model"] == LIGHTWEIGHT:
            return completion(LIGHTWEIGHT, '[{"term":"RRF"}]')
        if first_failure == "timeout":
            raise httpx.ReadTimeout(SECRET, request=request)
        if first_failure == "reasoning-only":
            return completion(PRIMARY, " ")
        return error(404, "model_not_found") if first_failure == "access" else error(429, "rate_limit_exceeded")

    service = provider(handler, default_model=LEGACY_MODEL)
    assert service.complete(MESSAGES, model=LEGACY_MODEL) == llm.LLMOutput('[{"term":"RRF"}]', LIGHTWEIGHT)
    assert models == [PRIMARY, LIGHTWEIGHT]


def test_stream_ignores_reasoning_and_falls_back_before_content(provider):
    models = []

    def handler(request):
        params = json.loads(request.content)
        model = params["model"]
        models.append(model)
        assert params["stream"] is True
        assert params["reasoning_format"] == "hidden"
        if model == PRIMARY:
            return stream_response(model, [{"reasoning": SECRET}, {"content": "  "}])
        return stream_response(model, [{"reasoning": SECRET}, {"content": "Real"}, {"content": " response."}])

    pieces = collect(provider(handler))
    assert pieces == [llm.LLMOutput("Real", LIGHTWEIGHT), llm.LLMOutput(" response.", LIGHTWEIGHT)]
    assert models == [PRIMARY, LIGHTWEIGHT]


def test_interrupted_stream_never_splices_models(provider):
    models = []

    def handler(request):
        model = json.loads(request.content)["model"]
        models.append(model)
        return stream_response(model, [{"content": "Partial"}], finished=False)

    service = provider(handler)

    async def consume():
        async with aclosing(service.stream(MESSAGES)) as stream:
            assert await anext(stream) == llm.LLMOutput("Partial", PRIMARY)
            with pytest.raises(llm.LLMUnavailableError):
                await anext(stream)

    asyncio.run(consume())
    assert models == [PRIMARY]


def test_api_uses_actual_fallback_model_preserves_history_and_sanitizes_errors(provider, tmp_path, caplog):
    fail_all = False

    def handler(request):
        if request.url.path.endswith("/models"):
            return httpx.Response(200, json={"data": [{"id": PRIMARY}, {"id": LIGHTWEIGHT}]})
        params = json.loads(request.content)
        if fail_all:
            return error(429, "rate_limit_exceeded")
        if params["model"] == PRIMARY:
            return error(403, "model_permission_denied")
        if params.get("stream"):
            return stream_response(LIGHTWEIGHT, [{"content": "Fallback answer."}])
        return completion(LIGHTWEIGHT, "Fallback answer.")

    app = create_app(Settings(data_dir=tmp_path, embedding_backend="tfidf"))
    app.state.llm = provider(handler)
    client = TestClient(app)
    token = client.post("/auth/guest", json={}).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    session = client.post("/sessions/create", json={}, headers=headers).json()["id"]
    app.state.repo.save_message(session, "assistant", "Historical answer.", model=LEGACY_MODEL)
    payload = {"session_id": session, "question": "Hello", "chat_mode": "general", "model": LEGACY_MODEL}

    assert client.post("/ask", json=payload, headers=headers).json()["model"] == LIGHTWEIGHT
    stream = client.post("/ask/stream", json=payload, headers=headers)
    assert 'event: done\ndata: {"model": "openai/gpt-oss-20b"' in stream.text
    saved = client.get(f"/sessions/{session}/messages", headers=headers).json()
    assert [message["model"] for message in saved if message["role"] == "assistant"] == [
        LEGACY_MODEL, LIGHTWEIGHT, LIGHTWEIGHT,
    ]
    fail_all = True
    failure = client.post("/ask", json=payload, headers=headers)
    assert failure.status_code == 429
    stream_failure = client.post("/ask/stream", json=payload, headers=headers)
    assert "event: error" in stream_failure.text and "event: done" not in stream_failure.text
    assert SECRET not in failure.text + stream_failure.text + caplog.text
    assert client.get("/ready").json()["llm_inference_status"] == "unavailable"


def test_provider_unavailable_and_empty_completions(provider):
    assert llm.LLMService("").model_diagnostics()["llm_model_availability"] == "unconfigured"

    def handler(request):
        if request.url.path.endswith("/models"):
            return error(401, "invalid_api_key")
        return completion(json.loads(request.content)["model"], None)

    service = provider(handler)
    assert service.model_diagnostics()["models"] == []
    assert service.model_diagnostics()["llm_model_availability"] == "unavailable"
    with pytest.raises(llm.LLMUnavailableError, match="Live AI is temporarily unavailable"):
        service.complete(MESSAGES)

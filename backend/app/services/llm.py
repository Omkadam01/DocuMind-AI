"""Groq GPT-OSS inference and account-level model availability."""

from __future__ import annotations

from dataclasses import dataclass
from threading import Lock
from time import monotonic
from typing import AsyncIterator

from groq import APIConnectionError, APIError, APIStatusError, AsyncGroq, Groq
from httpx import TransportError

from app.core.config import GROQ_MODEL_IDS, GROQ_MODELS, LIGHTWEIGHT_GROQ_MODEL, PRIMARY_GROQ_MODEL
from app.core.logging import logger


@dataclass(frozen=True)
class LLMOutput:
    content: str
    model: str


class LLMUnavailableError(RuntimeError):
    """Public error containing only application-controlled text."""

    def __init__(self, detail: str = "Live AI is temporarily unavailable. Please retry.", status_code: int = 503):
        super().__init__(detail)
        self.status_code = status_code


class LLMService:
    def __init__(
        self,
        api_key: str,
        default_model: str = PRIMARY_GROQ_MODEL,
        fallback_model: str = LIGHTWEIGHT_GROQ_MODEL,
        reasoning_effort: str = "low",
    ):
        self.api_key = (api_key or "").strip()
        self.default_model = default_model if default_model in GROQ_MODEL_IDS else PRIMARY_GROQ_MODEL
        self.fallback_model = fallback_model if fallback_model in GROQ_MODEL_IDS else LIGHTWEIGHT_GROQ_MODEL
        self.reasoning_effort = reasoning_effort if reasoning_effort in {"low", "medium", "high"} else "low"
        self._client = None
        self._discovery_lock = Lock()
        self._discovery = (0.0, "unknown", frozenset())
        self._last_inference = (0.0, "unverified")

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and not self.api_key.startswith("your_"))

    def _require_configuration(self) -> None:
        if not self.is_configured:
            raise LLMUnavailableError("Live AI is not configured on this server.")

    def _get_client(self):
        self._require_configuration()
        if self._client is None:
            self._client = Groq(api_key=self.api_key, timeout=20.0, max_retries=0)
        return self._client

    def model_diagnostics(self) -> dict:
        if self.is_configured:
            with self._discovery_lock:
                expires, availability, model_ids = self._discovery
                if monotonic() >= expires:
                    try:
                        catalog = self._get_client().models.list(timeout=4.0)
                        model_ids = GROQ_MODEL_IDS.intersection(item.id for item in catalog.data)
                        availability = "available" if model_ids else "no_supported_models"
                    except (APIError, TransportError):
                        logger.warning("Groq model discovery failed")
                        availability, model_ids = "unavailable", frozenset()
                    self._discovery = (monotonic() + 60, availability, model_ids)
        else:
            availability, model_ids = "unconfigured", frozenset()

        expires, inference_status = self._last_inference
        if availability != "available":
            inference_status = "unavailable"
        elif monotonic() >= expires:
            inference_status = "unverified"
        return {
            "default_model": next(
                (model for model in (self.default_model, self.fallback_model) if model in model_ids),
                next((model["id"] for model in GROQ_MODELS if model["id"] in model_ids), self.default_model),
            ),
            "llm_configured": self.is_configured,
            "llm_model_availability": availability,
            "llm_inference_status": inference_status,
            "models": [model for model in GROQ_MODELS if model["id"] in model_ids],
        }

    def _candidates(self, requested: str | None) -> tuple[str, ...]:
        chosen = requested if requested in GROQ_MODEL_IDS else self.default_model
        return tuple(dict.fromkeys((chosen, self.fallback_model)))

    def _request_parameters(self, model, messages, temperature, max_tokens) -> dict:
        return {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_completion_tokens": max_tokens,
            "reasoning_effort": self.reasoning_effort,
            "reasoning_format": "hidden",
        }

    def _record_inference(self, status: str) -> None:
        self._last_inference = (monotonic() + 300, status)

    @staticmethod
    def _can_fallback(exc: Exception) -> bool:
        if isinstance(exc, (APIConnectionError, TransportError, LLMUnavailableError)):
            return True
        if isinstance(exc, APIStatusError):
            return (
                exc.status_code in {403, 404, 408, 429}
                or exc.status_code >= 500
                or (
                    exc.status_code == 400
                    and exc.code in {"model_not_found", "model_decommissioned", "model_permission_denied"}
                )
            )
        return False

    @staticmethod
    def _public_error(exc: Exception) -> LLMUnavailableError:
        if isinstance(exc, APIStatusError) and exc.status_code == 429:
            return LLMUnavailableError("The AI provider rate limit was reached. Please retry shortly.", 429)
        return LLMUnavailableError()

    def complete(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float = 0.25,
        max_tokens: int = 1800,
    ) -> LLMOutput:
        client = self._get_client()
        candidates = self._candidates(model)
        for index, chosen in enumerate(candidates):
            try:
                response = client.chat.completions.create(
                    **self._request_parameters(chosen, messages, temperature, max_tokens),
                )
                content = response.choices[0].message.content if response.choices else None
                if not content or not content.strip():
                    raise LLMUnavailableError()
            except (APIError, TransportError, LLMUnavailableError) as exc:
                logger.warning("Groq completion failed for %s (%s)", chosen, type(exc).__name__)
                if index + 1 < len(candidates) and self._can_fallback(exc):
                    continue
                self._record_inference("unavailable")
                raise self._public_error(exc) from None

            self._record_inference("available")
            actual_model = response.model if response.model in GROQ_MODEL_IDS else chosen
            return LLMOutput(content, actual_model)

    async def stream(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float = 0.25,
        max_tokens: int = 1800,
    ) -> AsyncIterator[LLMOutput]:
        self._require_configuration()
        candidates = self._candidates(model)
        async with AsyncGroq(api_key=self.api_key, timeout=20.0, max_retries=0) as client:
            for index, chosen in enumerate(candidates):
                started = False
                finished = False
                prefix = ""
                try:
                    response = await client.chat.completions.create(
                        **self._request_parameters(chosen, messages, temperature, max_tokens),
                        stream=True,
                    )
                    async with response:
                        async for chunk in response:
                            if not chunk.choices:
                                continue
                            choice = chunk.choices[0]
                            finished = finished or choice.finish_reason is not None
                            token = choice.delta.content
                            if not token:
                                continue
                            if not started and not token.strip():
                                prefix += token
                                continue
                            actual_model = chunk.model if chunk.model in GROQ_MODEL_IDS else chosen
                            started = True
                            yield LLMOutput(prefix + token, actual_model)
                            prefix = ""

                    if not started or not finished:
                        raise LLMUnavailableError()
                except (APIError, TransportError, LLMUnavailableError) as exc:
                    logger.warning("Groq stream failed for %s (%s)", chosen, type(exc).__name__)
                    if not started and index + 1 < len(candidates) and self._can_fallback(exc):
                        continue
                    self._record_inference("unavailable")
                    raise self._public_error(exc) from None

                self._record_inference("available")
                return

"""Configurable Groq LLM service supporting true streaming and clean error handling."""

from __future__ import annotations

from typing import Dict, Iterator, List, Optional

from app.core.logging import logger


class LLMUnavailableError(RuntimeError):
    """Raised when the configured LLM provider cannot serve a live request."""


class LLMService:
    def __init__(self, api_key: str, default_model: str = "llama-3.3-70b-versatile"):
        self.api_key = (api_key or "").strip()
        self.default_model = default_model
        self._client = None

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and not self.api_key.startswith("your_"))

    def _get_client(self):
        if not self.is_configured:
            raise LLMUnavailableError(
                "GROQ_API_KEY is not configured on the server. Add a free Groq API key from "
                "console.groq.com to enable live AI generation."
            )
        if self._client is None:
            from groq import Groq

            self._client = Groq(api_key=self.api_key, timeout=60.0, max_retries=2)
        return self._client

    def complete(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.25,
        max_tokens: int = 1800,
    ) -> str:
        client = self._get_client()
        chosen = model or self.default_model
        try:
            resp = client.chat.completions.create(
                model=chosen,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return resp.choices[0].message.content or ""
        except Exception as exc:
            logger.warning("Groq completion error (%s): %s", chosen, type(exc).__name__)
            raise LLMUnavailableError(f"AI provider request failed ({type(exc).__name__}). Please retry.") from exc

    def stream(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.25,
        max_tokens: int = 1800,
    ) -> Iterator[str]:
        client = self._get_client()
        chosen = model or self.default_model
        try:
            stream_resp = client.chat.completions.create(
                model=chosen,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
            )
            for chunk in stream_resp:
                delta = chunk.choices[0].delta.content if chunk.choices else None
                if delta:
                    yield delta
        except Exception as exc:
            logger.warning("Groq stream error (%s): %s", chosen, type(exc).__name__)
            raise LLMUnavailableError(f"AI streaming failed ({type(exc).__name__}). Please retry.") from exc

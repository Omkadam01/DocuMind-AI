"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path
from typing import List


def _parse_origins(raw: str) -> List[str]:
    origins = [o.strip().rstrip("/") for o in raw.split(",") if o.strip()]
    return origins or [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]


@dataclass(frozen=True)
class Settings:
    app_name: str = "DocuMind AI API"
    app_version: str = "3.0.0"
    environment: str = field(default_factory=lambda: os.getenv("ENVIRONMENT", "development"))

    # Storage paths — mount a single persistent volume at DATA_DIR on Railway/Docker
    data_dir: Path = field(default_factory=lambda: Path(os.getenv("DATA_DIR", "data")).resolve())

    # LLM & Retrieval providers
    groq_api_key: str = field(default_factory=lambda: os.getenv("GROQ_API_KEY", ""))
    default_model: str = field(default_factory=lambda: os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"))
    embedding_backend: str = field(default_factory=lambda: os.getenv("EMBEDDING_BACKEND", "auto"))
    embedding_model: str = field(
        default_factory=lambda: os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    )

    # Chunking & retrieval defaults (character-based, accurately documented)
    chunk_size: int = field(default_factory=lambda: int(os.getenv("CHUNK_SIZE", "900")))
    chunk_overlap: int = field(default_factory=lambda: int(os.getenv("CHUNK_OVERLAP", "150")))
    default_top_k: int = field(default_factory=lambda: int(os.getenv("DEFAULT_TOP_K", "8")))
    max_context_chars: int = field(default_factory=lambda: int(os.getenv("MAX_CONTEXT_CHARS", "18000")))

    # Upload limits
    max_file_size_mb: int = field(default_factory=lambda: int(os.getenv("MAX_FILE_SIZE_MB", "25")))
    max_files_per_upload: int = field(default_factory=lambda: int(os.getenv("MAX_FILES_PER_UPLOAD", "10")))
    max_pdf_pages: int = field(default_factory=lambda: int(os.getenv("MAX_PDF_PAGES", "250")))
    max_docs_per_session: int = field(default_factory=lambda: int(os.getenv("MAX_DOCS_PER_SESSION", "30")))

    # Security & auth
    secret_key: str = field(
        default_factory=lambda: os.getenv("DOCUMIND_SECRET_KEY") or secrets.token_urlsafe(32)
    )
    token_ttl_hours: int = field(default_factory=lambda: int(os.getenv("TOKEN_TTL_HOURS", "168")))
    cors_origins: List[str] = field(
        default_factory=lambda: _parse_origins(
            os.getenv(
                "CORS_ORIGINS",
                "http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173",
            )
        )
    )

    # Rate limits (requests per minute)
    rate_limit_chat_rpm: int = field(default_factory=lambda: int(os.getenv("RATE_LIMIT_CHAT_RPM", "30")))
    rate_limit_upload_rpm: int = field(default_factory=lambda: int(os.getenv("RATE_LIMIT_UPLOAD_RPM", "15")))
    rate_limit_auth_rpm: int = field(default_factory=lambda: int(os.getenv("RATE_LIMIT_AUTH_RPM", "20")))

    # Supported Groq models — only models genuinely supported by Groq API
    supported_models: tuple[dict, ...] = (
        {
            "id": "llama-3.3-70b-versatile",
            "label": "LLaMA 3.3 70B Versatile",
            "provider": "Groq",
            "description": "High-quality reasoning and grounded synthesis",
            "context_window": 131072,
        },
        {
            "id": "llama-3.1-8b-instant",
            "label": "LLaMA 3.1 8B Instant",
            "provider": "Groq",
            "description": "Ultra-fast responses for concise questions and study drills",
            "context_window": 131072,
        },
        {
            "id": "mixtral-8x7b-32768",
            "label": "Mixtral 8x7B",
            "provider": "Groq",
            "description": "Balanced multilingual mixture-of-experts model",
            "context_window": 32768,
        },
    )

    @property
    def db_path(self) -> Path:
        return self.data_dir / "documind.db"

    @property
    def uploads_dir(self) -> Path:
        return self.data_dir / "uploads"

    @property
    def indexes_dir(self) -> Path:
        return self.data_dir / "indexes"

    @property
    def exports_dir(self) -> Path:
        return self.data_dir / "exports"

    def ensure_dirs(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.uploads_dir.mkdir(parents=True, exist_ok=True)
        self.indexes_dir.mkdir(parents=True, exist_ok=True)
        self.exports_dir.mkdir(parents=True, exist_ok=True)


def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_dirs()
    return settings

"""File validation, filename sanitization, and path safety helpers."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Tuple

from fastapi import HTTPException

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}

MIME_BY_EXT = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".txt": "text/plain",
    ".md": "text/markdown",
}

SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._ -]+")


def sanitize_filename(raw_name: str, fallback: str = "document") -> str:
    base = Path(raw_name or fallback).name
    cleaned = SAFE_FILENAME_RE.sub("_", base).strip(" ._")
    if not cleaned:
        cleaned = fallback
    if len(cleaned) > 160:
        stem = Path(cleaned).stem[:130]
        suffix = Path(cleaned).suffix[:20]
        cleaned = f"{stem}{suffix}"
    return cleaned


def compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def validate_upload_bytes(filename: str, content: bytes, max_file_size_mb: int) -> Tuple[str, str, str]:
    """
    Validate file extension, size, and magic bytes.
    Returns (safe_filename, ext, mime_type).
    """
    safe_name = sanitize_filename(filename)
    ext = Path(safe_name).suffix.lower()

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext or 'unknown'}'. Supported formats: PDF, DOCX, TXT, Markdown.",
        )

    if not content:
        raise HTTPException(status_code=400, detail=f"File '{safe_name}' is empty.")

    max_bytes = max_file_size_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File '{safe_name}' exceeds the {max_file_size_mb} MB upload limit.",
        )

    if ext == ".pdf":
        # Allow optional leading whitespace/BOM before %PDF-
        header = content[:1024]
        if b"%PDF-" not in header:
            raise HTTPException(
                status_code=400,
                detail=f"File '{safe_name}' does not appear to be a valid PDF document.",
            )
    elif ext == ".docx":
        # DOCX files are ZIP archives starting with PK\x03\x04
        if not content.startswith(b"PK\x03\x04"):
            raise HTTPException(
                status_code=400,
                detail=f"File '{safe_name}' does not appear to be a valid DOCX archive.",
            )
    elif ext in {".txt", ".md"}:
        # Reject binary files pretending to be text
        if b"\x00" in content[:4096]:
            raise HTTPException(
                status_code=400,
                detail=f"File '{safe_name}' contains binary data and cannot be parsed as text.",
            )

    return safe_name, ext, MIME_BY_EXT[ext]


def ensure_within_dir(base_dir: Path, target_path: Path) -> Path:
    resolved_base = base_dir.resolve()
    resolved_target = target_path.resolve()
    if resolved_base != resolved_target and resolved_base not in resolved_target.parents:
        raise HTTPException(status_code=400, detail="Invalid storage path.")
    return resolved_target

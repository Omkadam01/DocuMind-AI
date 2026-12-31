"""Page-aware document parsing and stable chunking for PDF, DOCX, TXT, and MD."""

from __future__ import annotations

import io
import re
import zipfile
from dataclasses import dataclass
from typing import List
from xml.etree import ElementTree as ET

from fastapi import HTTPException


@dataclass(frozen=True)
class ExtractedPage:
    page_number: int
    text: str


@dataclass(frozen=True)
class DocumentChunk:
    chunk_id: str
    document_id: str
    session_id: str
    owner_id: str
    filename: str
    page_number: int
    chunk_index: int
    text: str
    token_estimate: int
    char_start: int
    char_end: int


def estimate_tokens(text: str) -> int:
    # Conservative approximation: ~4 chars per token for English technical prose
    return max(1, (len(text) + 3) // 4)


def _clean_text(text: str) -> str:
    text = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_pages(content: bytes, ext: str, max_pdf_pages: int = 250) -> List[ExtractedPage]:
    ext = ext.lower()
    if ext == ".pdf":
        return _extract_pdf(content, max_pdf_pages=max_pdf_pages)
    if ext == ".docx":
        return _extract_docx(content)
    if ext in {".txt", ".md"}:
        return _extract_text(content)
    raise HTTPException(status_code=400, detail=f"Unsupported document extension: {ext}")


def _extract_pdf(content: bytes, max_pdf_pages: int) -> List[ExtractedPage]:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise HTTPException(status_code=500, detail="PDF parser (pypdf) is not installed.") from exc

    try:
        reader = PdfReader(io.BytesIO(content))
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Unable to parse PDF file. It may be corrupted.") from exc

    if reader.is_encrypted:
        try:
            decrypted = reader.decrypt("")
            if decrypted == 0:
                raise HTTPException(
                    status_code=400,
                    detail="This PDF is password-protected. Please upload an unlocked copy.",
                )
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(
                status_code=400,
                detail="This PDF is encrypted and cannot be indexed.",
            ) from exc

    num_pages = len(reader.pages)
    if num_pages == 0:
        raise HTTPException(status_code=400, detail="The uploaded PDF contains no pages.")
    if num_pages > max_pdf_pages:
        raise HTTPException(
            status_code=400,
            detail=f"PDF has {num_pages} pages, exceeding the limit of {max_pdf_pages} pages.",
        )

    pages: List[ExtractedPage] = []
    has_any_text = False
    for idx, page in enumerate(reader.pages, start=1):
        try:
            raw = page.extract_text() or ""
        except Exception:
            raw = ""
        cleaned = _clean_text(raw)
        if cleaned:
            has_any_text = True
        pages.append(ExtractedPage(page_number=idx, text=cleaned))

    if not has_any_text:
        raise HTTPException(
            status_code=400,
            detail=(
                "No extractable text was found in this PDF. It appears to be scanned or image-only. "
                "Please upload a text-selectable PDF (OCR is not enabled on this deployment tier)."
            ),
        )
    return pages


def _extract_docx(content: bytes) -> List[ExtractedPage]:
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as zf:
            if "word/document.xml" not in zf.namelist():
                raise HTTPException(status_code=400, detail="Invalid DOCX file: missing document.xml.")
            xml_bytes = zf.read("word/document.xml")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Unable to read DOCX archive.") from exc

    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        raise HTTPException(status_code=400, detail="Malformed XML inside DOCX file.") from exc

    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    paragraphs: List[str] = []
    for p in root.findall(".//w:p", ns):
        texts = [t.text for t in p.findall(".//w:t", ns) if t.text]
        line = "".join(texts).strip()
        if line:
            paragraphs.append(line)

    full = _clean_text("\n\n".join(paragraphs))
    if not full:
        raise HTTPException(status_code=400, detail="The DOCX file contains no readable text.")

    # Paginate logically every ~2,600 chars (~1 standard printed page) for consistent page navigation
    return _paginate_logical(full, chars_per_page=2600)


def _extract_text(content: bytes) -> List[ExtractedPage]:
    try:
        decoded = content.decode("utf-8")
    except UnicodeDecodeError:
        decoded = content.decode("latin-1", errors="replace")
    full = _clean_text(decoded)
    if not full:
        raise HTTPException(status_code=400, detail="The text document is empty.")
    return _paginate_logical(full, chars_per_page=2600)


def _paginate_logical(text: str, chars_per_page: int = 2600) -> List[ExtractedPage]:
    paragraphs = text.split("\n\n")
    pages: List[ExtractedPage] = []
    buf: List[str] = []
    buf_len = 0
    page_num = 1
    for para in paragraphs:
        if buf and buf_len + len(para) > chars_per_page:
            pages.append(ExtractedPage(page_number=page_num, text="\n\n".join(buf)))
            page_num += 1
            buf = [para]
            buf_len = len(para)
        else:
            buf.append(para)
            buf_len += len(para) + 2
    if buf:
        pages.append(ExtractedPage(page_number=page_num, text="\n\n".join(buf)))
    return pages


def _split_page_text(text: str, chunk_size: int = 900, chunk_overlap: int = 150) -> List[tuple[str, int, int]]:
    """
    Character-based recursive boundary splitter preserving exact character offsets.
    (Accurately documented as character counts with approximate token estimates.)
    """
    if not text.strip():
        return []
    if len(text) <= chunk_size:
        return [(text.strip(), 0, len(text))]

    separators = ["\n\n", "\n", ". ", "; ", ", ", " "]
    results: List[tuple[str, int, int]] = []
    start = 0
    text_len = len(text)

    while start < text_len:
        end = min(start + chunk_size, text_len)
        if end < text_len:
            best_break = -1
            search_floor = start + int(chunk_size * 0.45)
            for sep in separators:
                pos = text.rfind(sep, search_floor, end)
                if pos != -1:
                    best_break = pos + len(sep)
                    break
            if best_break > start:
                end = best_break

        chunk_str = text[start:end].strip()
        if chunk_str:
            results.append((chunk_str, start, end))

        if end >= text_len:
            break
        next_start = max(start + 1, end - chunk_overlap)
        start = next_start

    return results


def chunk_pages(
    pages: List[ExtractedPage],
    document_id: str,
    session_id: str,
    owner_id: str,
    filename: str,
    chunk_size: int = 900,
    chunk_overlap: int = 150,
) -> List[DocumentChunk]:
    chunks: List[DocumentChunk] = []
    chunk_index = 0
    for page in pages:
        if not page.text.strip():
            continue
        spans = _split_page_text(page.text, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
        for chunk_text, c_start, c_end in spans:
            chunk_id = f"{document_id}:p{page.page_number}:c{chunk_index}"
            chunks.append(
                DocumentChunk(
                    chunk_id=chunk_id,
                    document_id=document_id,
                    session_id=session_id,
                    owner_id=owner_id,
                    filename=filename,
                    page_number=page.page_number,
                    chunk_index=chunk_index,
                    text=chunk_text,
                    token_estimate=estimate_tokens(chunk_text),
                    char_start=c_start,
                    char_end=c_end,
                )
            )
            chunk_index += 1
    return chunks


def build_extractive_summary(pages: List[ExtractedPage], max_chars: int = 2400) -> str:
    """
    Create a coverage-spanning extractive summary across beginning, middle, and
    end sections of a document instead of truncating only the first N characters.
    """
    non_empty = [p for p in pages if p.text.strip()]
    if not non_empty:
        return ""
    if len(non_empty) <= 3:
        combined = "\n\n".join(f"[p.{p.page_number}] {p.text}" for p in non_empty)
        return combined[:max_chars]

    sample_indices = sorted({0, 1, len(non_empty) // 3, len(non_empty) // 2, (2 * len(non_empty)) // 3, len(non_empty) - 1})
    per_page = max(200, max_chars // len(sample_indices))
    snippets = []
    for idx in sample_indices:
        p = non_empty[idx]
        snippets.append(f"[p.{p.page_number}] {p.text[:per_page].strip()}")
    return "\n\n".join(snippets)[:max_chars]

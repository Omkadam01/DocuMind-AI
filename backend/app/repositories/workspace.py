"""Repository layer for persistent sessions, documents, chunks, messages, and artifacts."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from fastapi import HTTPException

from app.core.database import Database, utc_now_iso
from app.rag.ingestion import build_extractive_summary, chunk_pages, extract_pages
from app.rag.retrieval import IndexedChunk
from app.security.validation import compute_sha256, ensure_within_dir, validate_upload_bytes


class WorkspaceRepository:
    def __init__(self, db: Database, uploads_dir: Path, chunk_size: int = 900, chunk_overlap: int = 150):
        self.db = db
        self.uploads_dir = Path(uploads_dir).resolve()
        self.uploads_dir.mkdir(parents=True, exist_ok=True)
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    # ── Sessions ─────────────────────────────────────────────────────────────

    def create_session(
        self,
        owner_id: str,
        name: str = "New Workspace",
        group_name: str = "",
        chat_mode: str = "document",
        is_demo: bool = False,
    ) -> Dict:
        sid = str(uuid.uuid4())
        now = utc_now_iso()
        clean_name = (name or "New Workspace").strip()[:120]
        clean_mode = chat_mode if chat_mode in ("document", "general", "web", "comparative", "research") else "document"
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO chat_sessions (id, owner_id, name, group_name, pinned, archived, is_demo, chat_mode, created_at, updated_at)
                VALUES (?, ?, ?, ?, 0, 0, ?, ?, ?, ?)
                """,
                (sid, owner_id, clean_name, group_name.strip()[:60], int(is_demo), clean_mode, now, now),
            )
        return {
            "id": sid,
            "session_id": sid,
            "name": clean_name,
            "group_name": group_name.strip()[:60],
            "pinned": False,
            "archived": False,
            "is_demo": is_demo,
            "chat_mode": clean_mode,
            "created_at": now,
            "updated_at": now,
            "message_count": 0,
            "document_count": 0,
        }

    def list_sessions(self, owner_id: str, include_archived: bool = False) -> List[Dict]:
        query = """
            SELECT s.id, s.name, s.group_name, s.pinned, s.archived, s.is_demo, s.chat_mode,
                   s.created_at, s.updated_at,
                   (SELECT COUNT(*) FROM chat_messages m WHERE m.session_id = s.id) AS message_count,
                   (SELECT COUNT(*) FROM documents d WHERE d.session_id = s.id) AS document_count
            FROM chat_sessions s
            WHERE s.owner_id = ?
        """
        params: list = [owner_id]
        if not include_archived:
            query += " AND s.archived = 0"
        query += " ORDER BY s.pinned DESC, s.updated_at DESC"
        with self.db.connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [
            {
                "id": r["id"],
                "session_id": r["id"],
                "name": r["name"],
                "group_name": r["group_name"] or "",
                "pinned": bool(r["pinned"]),
                "archived": bool(r["archived"]),
                "is_demo": bool(r["is_demo"]),
                "chat_mode": r["chat_mode"],
                "created_at": r["created_at"],
                "updated_at": r["updated_at"],
                "message_count": r["message_count"],
                "document_count": r["document_count"],
            }
            for r in rows
        ]

    def get_owned_session(self, session_id: str, owner_id: str) -> Dict:
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT * FROM chat_sessions WHERE id = ? AND owner_id = ?",
                (session_id, owner_id),
            ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Session not found.")
        return dict(row)

    def update_session(
        self,
        session_id: str,
        owner_id: str,
        name: Optional[str] = None,
        group_name: Optional[str] = None,
        pinned: Optional[bool] = None,
        archived: Optional[bool] = None,
        chat_mode: Optional[str] = None,
    ) -> Dict:
        self.get_owned_session(session_id, owner_id)
        fields = []
        values = []
        if name is not None:
            fields.append("name = ?")
            values.append(name.strip()[:120] or "Untitled Workspace")
        if group_name is not None:
            fields.append("group_name = ?")
            values.append(group_name.strip()[:60])
        if pinned is not None:
            fields.append("pinned = ?")
            values.append(int(pinned))
        if archived is not None:
            fields.append("archived = ?")
            values.append(int(archived))
        if chat_mode is not None and chat_mode in ("document", "general", "web", "comparative", "research"):
            fields.append("chat_mode = ?")
            values.append(chat_mode)
        if fields:
            fields.append("updated_at = ?")
            values.append(utc_now_iso())
            values.extend([session_id, owner_id])
            with self.db.connect() as conn:
                conn.execute(
                    f"UPDATE chat_sessions SET {', '.join(fields)} WHERE id = ? AND owner_id = ?",
                    values,
                )
        updated = self.get_owned_session(session_id, owner_id)
        updated["session_id"] = updated["id"]
        updated["pinned"] = bool(updated["pinned"])
        updated["archived"] = bool(updated["archived"])
        updated["is_demo"] = bool(updated["is_demo"])
        return updated

    def delete_session(self, session_id: str, owner_id: str) -> None:
        self.get_owned_session(session_id, owner_id)
        with self.db.connect() as conn:
            docs = conn.execute(
                "SELECT storage_path FROM documents WHERE session_id = ? AND owner_id = ?",
                (session_id, owner_id),
            ).fetchall()
            conn.execute("DELETE FROM chat_sessions WHERE id = ? AND owner_id = ?", (session_id, owner_id))
        for d in docs:
            try:
                p = ensure_within_dir(self.uploads_dir, Path(d["storage_path"]))
                if p.exists():
                    p.unlink()
            except Exception:
                pass

    # ── Messages ─────────────────────────────────────────────────────────────

    def save_message(
        self,
        session_id: str,
        role: str,
        content: str,
        sources: Optional[list] = None,
        citations: Optional[list] = None,
        page_refs: Optional[dict] = None,
        web_results: Optional[list] = None,
        retrieval_mode: str = "",
        chat_mode: str = "document",
        model: str = "",
        pipeline_events: Optional[list] = None,
        follow_ups: Optional[list] = None,
        evidence_status: str = "",
    ) -> int:
        ts = utc_now_iso()
        with self.db.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO chat_messages (
                    session_id, role, content, sources, citations, page_refs, web_results,
                    retrieval_mode, chat_mode, model, pipeline_events, follow_ups, evidence_status, timestamp
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    role,
                    content,
                    json.dumps(sources or []),
                    json.dumps(citations or []),
                    json.dumps(page_refs or {}),
                    json.dumps(web_results or []),
                    retrieval_mode,
                    chat_mode,
                    model,
                    json.dumps(pipeline_events or []),
                    json.dumps(follow_ups or []),
                    evidence_status,
                    ts,
                ),
            )
            conn.execute("UPDATE chat_sessions SET updated_at = ? WHERE id = ?", (ts, session_id))
            return int(cur.lastrowid)

    def get_messages(self, session_id: str, owner_id: str) -> List[Dict]:
        self.get_owned_session(session_id, owner_id)
        with self.db.connect() as conn:
            rows = conn.execute(
                """
                SELECT id, role, content, sources, citations, page_refs, web_results,
                       retrieval_mode, chat_mode, model, pipeline_events, follow_ups, evidence_status, timestamp
                FROM chat_messages WHERE session_id = ? ORDER BY id ASC
                """,
                (session_id,),
            ).fetchall()
        return [
            {
                "id": r["id"],
                "role": r["role"],
                "content": r["content"],
                "sources": json.loads(r["sources"] or "[]"),
                "citations": json.loads(r["citations"] or "[]"),
                "page_refs": json.loads(r["page_refs"] or "{}"),
                "web_results": json.loads(r["web_results"] or "[]"),
                "retrieval_mode": r["retrieval_mode"] or "",
                "chat_mode": r["chat_mode"] or "document",
                "model": r["model"] or "",
                "pipeline_events": json.loads(r["pipeline_events"] or "[]"),
                "follow_ups": json.loads(r["follow_ups"] or "[]"),
                "evidence_status": r["evidence_status"] or "",
                "timestamp": r["timestamp"],
            }
            for r in rows
        ]

    # ── Documents & Ingestion ────────────────────────────────────────────────

    def ingest_file(
        self,
        session_id: str,
        owner_id: str,
        raw_filename: str,
        content: bytes,
        max_file_size_mb: int = 25,
        max_pdf_pages: int = 250,
        max_docs_per_session: int = 30,
    ) -> Dict:
        self.get_owned_session(session_id, owner_id)
        safe_name, ext, mime_type = validate_upload_bytes(raw_filename, content, max_file_size_mb=max_file_size_mb)
        sha = compute_sha256(content)

        with self.db.connect() as conn:
            existing = conn.execute(
                "SELECT id, display_name, page_count, chunk_count, status, uploaded_at FROM documents WHERE session_id = ? AND sha256 = ?",
                (session_id, sha),
            ).fetchone()
            if existing:
                return {
                    "id": existing["id"],
                    "filename": existing["display_name"],
                    "display_name": existing["display_name"],
                    "pages": existing["page_count"],
                    "chunks": existing["chunk_count"],
                    "status": existing["status"],
                    "duplicate": True,
                    "uploaded_at": existing["uploaded_at"],
                }

            doc_count = conn.execute(
                "SELECT COUNT(*) FROM documents WHERE session_id = ?",
                (session_id,),
            ).fetchone()[0]
            if doc_count >= max_docs_per_session:
                raise HTTPException(
                    status_code=400,
                    detail=f"Document limit reached ({max_docs_per_session} documents per workspace).",
                )

        pages = extract_pages(content, ext, max_pdf_pages=max_pdf_pages)
        doc_id = str(uuid.uuid4())
        storage_path = ensure_within_dir(self.uploads_dir, self.uploads_dir / f"{doc_id}{ext}")
        storage_path.write_bytes(content)

        chunks = chunk_pages(
            pages=pages,
            document_id=doc_id,
            session_id=session_id,
            owner_id=owner_id,
            filename=safe_name,
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
        )
        summary = build_extractive_summary(pages)
        now = utc_now_iso()

        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO documents (
                    id, session_id, owner_id, filename, display_name, mime_type, file_ext,
                    size_bytes, sha256, storage_path, page_count, chunk_count, status,
                    error_message, tags, collection_name, summary, uploaded_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ready', '', '[]', '', ?, ?, ?)
                """,
                (
                    doc_id,
                    session_id,
                    owner_id,
                    safe_name,
                    safe_name,
                    mime_type,
                    ext,
                    len(content),
                    sha,
                    str(storage_path),
                    len(pages),
                    len(chunks),
                    summary,
                    now,
                    now,
                ),
            )
            conn.executemany(
                "INSERT INTO document_pages (document_id, page_number, text, char_count) VALUES (?, ?, ?, ?)",
                [(doc_id, p.page_number, p.text, len(p.text)) for p in pages],
            )
            conn.executemany(
                """
                INSERT INTO document_chunks (
                    chunk_id, document_id, session_id, owner_id, filename,
                    page_number, chunk_index, text, token_estimate, char_start, char_end
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        c.chunk_id,
                        c.document_id,
                        c.session_id,
                        c.owner_id,
                        c.filename,
                        c.page_number,
                        c.chunk_index,
                        c.text,
                        c.token_estimate,
                        c.char_start,
                        c.char_end,
                    )
                    for c in chunks
                ],
            )
            conn.execute("UPDATE chat_sessions SET updated_at = ? WHERE id = ?", (now, session_id))

        return {
            "id": doc_id,
            "filename": safe_name,
            "display_name": safe_name,
            "mime_type": mime_type,
            "file_ext": ext,
            "size_bytes": len(content),
            "sha256": sha,
            "pages": len(pages),
            "chunks": len(chunks),
            "status": "ready",
            "duplicate": False,
            "uploaded_at": now,
        }

    def list_documents(self, session_id: str, owner_id: str) -> List[Dict]:
        self.get_owned_session(session_id, owner_id)
        with self.db.connect() as conn:
            rows = conn.execute(
                """
                SELECT id, filename, display_name, mime_type, file_ext, size_bytes, sha256,
                       page_count, chunk_count, status, error_message, tags, collection_name,
                       summary, uploaded_at, updated_at
                FROM documents WHERE session_id = ? AND owner_id = ?
                ORDER BY uploaded_at DESC
                """,
                (session_id, owner_id),
            ).fetchall()
        return [
            {
                "id": r["id"],
                "filename": r["display_name"],
                "display_name": r["display_name"],
                "original_filename": r["filename"],
                "mime_type": r["mime_type"],
                "file_ext": r["file_ext"],
                "size_bytes": r["size_bytes"],
                "sha256": r["sha256"],
                "pages": r["page_count"],
                "chunks": r["chunk_count"],
                "status": r["status"],
                "error_message": r["error_message"] or "",
                "tags": json.loads(r["tags"] or "[]"),
                "collection_name": r["collection_name"] or "",
                "summary": r["summary"] or "",
                "uploaded_at": r["uploaded_at"],
                "updated_at": r["updated_at"],
            }
            for r in rows
        ]

    def get_owned_document(self, document_id: str, owner_id: str) -> Dict:
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT * FROM documents WHERE id = ? AND owner_id = ?",
                (document_id, owner_id),
            ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Document not found.")
        return dict(row)

    def update_document(
        self,
        document_id: str,
        owner_id: str,
        display_name: Optional[str] = None,
        tags: Optional[List[str]] = None,
        collection_name: Optional[str] = None,
    ) -> Dict:
        doc = self.get_owned_document(document_id, owner_id)
        fields = []
        values = []
        if display_name is not None and display_name.strip():
            clean = display_name.strip()[:160]
            fields.append("display_name = ?")
            values.append(clean)
            with self.db.connect() as conn:
                conn.execute("UPDATE document_chunks SET filename = ? WHERE document_id = ?", (clean, document_id))
        if tags is not None:
            clean_tags = [t.strip()[:30] for t in tags if t and t.strip()][:10]
            fields.append("tags = ?")
            values.append(json.dumps(clean_tags))
        if collection_name is not None:
            fields.append("collection_name = ?")
            values.append(collection_name.strip()[:60])
        if fields:
            fields.append("updated_at = ?")
            values.append(utc_now_iso())
            values.extend([document_id, owner_id])
            with self.db.connect() as conn:
                conn.execute(
                    f"UPDATE documents SET {', '.join(fields)} WHERE id = ? AND owner_id = ?",
                    values,
                )
        updated = self.get_owned_document(document_id, owner_id)
        updated["filename"] = updated["display_name"]
        updated["pages"] = updated["page_count"]
        updated["chunks"] = updated["chunk_count"]
        updated["tags"] = json.loads(updated["tags"] or "[]")
        updated.pop("storage_path", None)
        return updated

    def delete_document(self, document_id: str, owner_id: str) -> None:
        doc = self.get_owned_document(document_id, owner_id)
        with self.db.connect() as conn:
            conn.execute("DELETE FROM documents WHERE id = ? AND owner_id = ?", (document_id, owner_id))
        try:
            p = ensure_within_dir(self.uploads_dir, Path(doc["storage_path"]))
            if p.exists():
                p.unlink()
        except Exception:
            pass

    def reindex_document(self, document_id: str, owner_id: str, max_pdf_pages: int = 250) -> Dict:
        doc = self.get_owned_document(document_id, owner_id)
        storage_path = ensure_within_dir(self.uploads_dir, Path(doc["storage_path"]))
        if not storage_path.exists():
            raise HTTPException(status_code=404, detail="Original stored file is unavailable for reindexing.")
        content = storage_path.read_bytes()
        pages = extract_pages(content, doc["file_ext"], max_pdf_pages=max_pdf_pages)
        chunks = chunk_pages(
            pages=pages,
            document_id=document_id,
            session_id=doc["session_id"],
            owner_id=owner_id,
            filename=doc["display_name"],
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
        )
        summary = build_extractive_summary(pages)
        now = utc_now_iso()
        with self.db.connect() as conn:
            conn.execute("DELETE FROM document_pages WHERE document_id = ?", (document_id,))
            conn.execute("DELETE FROM document_chunks WHERE document_id = ?", (document_id,))
            conn.executemany(
                "INSERT INTO document_pages (document_id, page_number, text, char_count) VALUES (?, ?, ?, ?)",
                [(document_id, p.page_number, p.text, len(p.text)) for p in pages],
            )
            conn.executemany(
                """
                INSERT INTO document_chunks (
                    chunk_id, document_id, session_id, owner_id, filename,
                    page_number, chunk_index, text, token_estimate, char_start, char_end
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        c.chunk_id,
                        c.document_id,
                        c.session_id,
                        c.owner_id,
                        c.filename,
                        c.page_number,
                        c.chunk_index,
                        c.text,
                        c.token_estimate,
                        c.char_start,
                        c.char_end,
                    )
                    for c in chunks
                ],
            )
            conn.execute(
                "UPDATE documents SET page_count = ?, chunk_count = ?, summary = ?, status = 'ready', error_message = '', updated_at = ? WHERE id = ?",
                (len(pages), len(chunks), summary, now, document_id),
            )
        return {"id": document_id, "pages": len(pages), "chunks": len(chunks), "status": "ready"}

    def get_document_pages(self, document_id: str, owner_id: str) -> List[Dict]:
        self.get_owned_document(document_id, owner_id)
        with self.db.connect() as conn:
            rows = conn.execute(
                "SELECT page_number, text, char_count FROM document_pages WHERE document_id = ? ORDER BY page_number ASC",
                (document_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_pages_for_documents(self, doc_ids: Sequence[str], owner_id: str) -> Dict[str, List[Dict]]:
        if not doc_ids:
            return {}
        placeholders = ",".join("?" for _ in doc_ids)
        with self.db.connect() as conn:
            rows = conn.execute(
                f"""
                SELECT p.document_id, p.page_number, p.text
                FROM document_pages p
                JOIN documents d ON d.id = p.document_id
                WHERE p.document_id IN ({placeholders}) AND d.owner_id = ?
                ORDER BY p.document_id, p.page_number ASC
                """,
                [*doc_ids, owner_id],
            ).fetchall()
        result: Dict[str, List[Dict]] = {}
        for r in rows:
            result.setdefault(r["document_id"], []).append(
                {"page_number": r["page_number"], "text": r["text"]}
            )
        return result

    def load_session_chunks(self, session_id: str, owner_id: str) -> List[IndexedChunk]:
        self.get_owned_session(session_id, owner_id)
        with self.db.connect() as conn:
            rows = conn.execute(
                """
                SELECT chunk_id, document_id, filename, page_number, chunk_index, text, token_estimate
                FROM document_chunks WHERE session_id = ? AND owner_id = ?
                ORDER BY document_id, chunk_index ASC
                """,
                (session_id, owner_id),
            ).fetchall()
        return [
            IndexedChunk(
                chunk_id=r["chunk_id"],
                document_id=r["document_id"],
                filename=r["filename"],
                page_number=r["page_number"],
                chunk_index=r["chunk_index"],
                text=r["text"],
                token_estimate=r["token_estimate"],
            )
            for r in rows
        ]

    # ── Artifacts ────────────────────────────────────────────────────────────

    def create_artifact(
        self,
        session_id: str,
        owner_id: str,
        title: str,
        artifact_type: str,
        content: str,
        structured_data: Optional[dict] = None,
        citations: Optional[list] = None,
        source_doc_ids: Optional[list] = None,
    ) -> Dict:
        self.get_owned_session(session_id, owner_id)
        aid = str(uuid.uuid4())
        now = utc_now_iso()
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO artifacts (
                    id, session_id, owner_id, title, artifact_type, content,
                    structured_data, citations, source_doc_ids, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    aid,
                    session_id,
                    owner_id,
                    title.strip()[:160] or "Untitled Artifact",
                    artifact_type,
                    content,
                    json.dumps(structured_data or {}),
                    json.dumps(citations or []),
                    json.dumps(source_doc_ids or []),
                    now,
                    now,
                ),
            )
        return self.get_artifact(aid, owner_id)

    def list_artifacts(self, session_id: str, owner_id: str) -> List[Dict]:
        self.get_owned_session(session_id, owner_id)
        with self.db.connect() as conn:
            rows = conn.execute(
                """
                SELECT id, session_id, title, artifact_type, content, structured_data,
                       citations, source_doc_ids, created_at, updated_at
                FROM artifacts WHERE session_id = ? AND owner_id = ?
                ORDER BY updated_at DESC
                """,
                (session_id, owner_id),
            ).fetchall()
        return [
            {
                "id": r["id"],
                "session_id": r["session_id"],
                "title": r["title"],
                "artifact_type": r["artifact_type"],
                "content": r["content"],
                "structured_data": json.loads(r["structured_data"] or "{}"),
                "citations": json.loads(r["citations"] or "[]"),
                "source_doc_ids": json.loads(r["source_doc_ids"] or "[]"),
                "created_at": r["created_at"],
                "updated_at": r["updated_at"],
            }
            for r in rows
        ]

    def get_artifact(self, artifact_id: str, owner_id: str) -> Dict:
        with self.db.connect() as conn:
            r = conn.execute(
                "SELECT * FROM artifacts WHERE id = ? AND owner_id = ?",
                (artifact_id, owner_id),
            ).fetchone()
        if not r:
            raise HTTPException(status_code=404, detail="Artifact not found.")
        return {
            "id": r["id"],
            "session_id": r["session_id"],
            "title": r["title"],
            "artifact_type": r["artifact_type"],
            "content": r["content"],
            "structured_data": json.loads(r["structured_data"] or "{}"),
            "citations": json.loads(r["citations"] or "[]"),
            "source_doc_ids": json.loads(r["source_doc_ids"] or "[]"),
            "created_at": r["created_at"],
            "updated_at": r["updated_at"],
        }

    def update_artifact(self, artifact_id: str, owner_id: str, title: Optional[str] = None, content: Optional[str] = None) -> Dict:
        self.get_artifact(artifact_id, owner_id)
        fields = []
        values = []
        if title is not None:
            fields.append("title = ?")
            values.append(title.strip()[:160] or "Untitled Artifact")
        if content is not None:
            fields.append("content = ?")
            values.append(content)
        if fields:
            fields.append("updated_at = ?")
            values.append(utc_now_iso())
            values.extend([artifact_id, owner_id])
            with self.db.connect() as conn:
                conn.execute(f"UPDATE artifacts SET {', '.join(fields)} WHERE id = ? AND owner_id = ?", values)
        return self.get_artifact(artifact_id, owner_id)

    def delete_artifact(self, artifact_id: str, owner_id: str) -> None:
        self.get_artifact(artifact_id, owner_id)
        with self.db.connect() as conn:
            conn.execute("DELETE FROM artifacts WHERE id = ? AND owner_id = ?", (artifact_id, owner_id))

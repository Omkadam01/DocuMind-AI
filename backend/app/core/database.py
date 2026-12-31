"""SQLite persistence layer with WAL mode, foreign keys, and safe v3 migrations."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from app.core.logging import logger


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Database:
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=30.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        conn.execute("PRAGMA busy_timeout=5000;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    email TEXT UNIQUE,
                    display_name TEXT NOT NULL,
                    password_hash TEXT,
                    role TEXT NOT NULL DEFAULT 'user', -- user | guest | demo
                    is_guest INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    last_seen_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS auth_tokens (
                    token_hash TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS chat_sessions (
                    id TEXT PRIMARY KEY,
                    owner_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    group_name TEXT DEFAULT '',
                    pinned INTEGER NOT NULL DEFAULT 0,
                    archived INTEGER NOT NULL DEFAULT 0,
                    is_demo INTEGER NOT NULL DEFAULT 0,
                    chat_mode TEXT NOT NULL DEFAULT 'document',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY(owner_id) REFERENCES users(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS chat_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    sources TEXT DEFAULT '[]',
                    citations TEXT DEFAULT '[]',
                    page_refs TEXT DEFAULT '{}',
                    web_results TEXT DEFAULT '[]',
                    retrieval_mode TEXT DEFAULT '',
                    chat_mode TEXT DEFAULT 'document',
                    model TEXT DEFAULT '',
                    pipeline_events TEXT DEFAULT '[]',
                    follow_ups TEXT DEFAULT '[]',
                    evidence_status TEXT DEFAULT '',
                    timestamp TEXT NOT NULL,
                    FOREIGN KEY(session_id) REFERENCES chat_sessions(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    owner_id TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    display_name TEXT NOT NULL,
                    mime_type TEXT NOT NULL,
                    file_ext TEXT NOT NULL,
                    size_bytes INTEGER NOT NULL,
                    sha256 TEXT NOT NULL,
                    storage_path TEXT NOT NULL,
                    page_count INTEGER NOT NULL DEFAULT 0,
                    chunk_count INTEGER NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'pending', -- pending|parsing|chunking|indexing|ready|error
                    error_message TEXT DEFAULT '',
                    tags TEXT DEFAULT '[]',
                    collection_name TEXT DEFAULT '',
                    summary TEXT DEFAULT '',
                    uploaded_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY(session_id) REFERENCES chat_sessions(id) ON DELETE CASCADE,
                    FOREIGN KEY(owner_id) REFERENCES users(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS document_pages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    document_id TEXT NOT NULL,
                    page_number INTEGER NOT NULL,
                    text TEXT NOT NULL,
                    char_count INTEGER NOT NULL,
                    UNIQUE(document_id, page_number),
                    FOREIGN KEY(document_id) REFERENCES documents(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS document_chunks (
                    chunk_id TEXT PRIMARY KEY,
                    document_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    owner_id TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    page_number INTEGER NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    text TEXT NOT NULL,
                    token_estimate INTEGER NOT NULL,
                    char_start INTEGER NOT NULL DEFAULT 0,
                    char_end INTEGER NOT NULL DEFAULT 0,
                    FOREIGN KEY(document_id) REFERENCES documents(id) ON DELETE CASCADE,
                    FOREIGN KEY(session_id) REFERENCES chat_sessions(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS artifacts (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    owner_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    artifact_type TEXT NOT NULL, -- report|summary|comparison|notes|table|study_set
                    content TEXT NOT NULL,
                    structured_data TEXT DEFAULT '{}',
                    citations TEXT DEFAULT '[]',
                    source_doc_ids TEXT DEFAULT '[]',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY(session_id) REFERENCES chat_sessions(id) ON DELETE CASCADE,
                    FOREIGN KEY(owner_id) REFERENCES users(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS legacy_quarantine (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_table TEXT NOT NULL,
                    legacy_id TEXT,
                    payload TEXT NOT NULL,
                    quarantined_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_sessions_owner ON chat_sessions(owner_id, updated_at DESC);
                CREATE INDEX IF NOT EXISTS idx_messages_session ON chat_messages(session_id, id ASC);
                CREATE INDEX IF NOT EXISTS idx_docs_session ON documents(session_id, uploaded_at DESC);
                CREATE INDEX IF NOT EXISTS idx_docs_sha ON documents(session_id, sha256);
                CREATE INDEX IF NOT EXISTS idx_chunks_session ON document_chunks(session_id);
                CREATE INDEX IF NOT EXISTS idx_chunks_doc ON document_chunks(document_id);
                CREATE INDEX IF NOT EXISTS idx_artifacts_session ON artifacts(session_id, updated_at DESC);
                """
            )
            self._quarantine_legacy_if_present(conn)

    def _quarantine_legacy_if_present(self, conn: sqlite3.Connection) -> None:
        """
        Safely quarantine v2 rows from `uploaded_docs` without exposing unowned
        legacy data to newly created or unauthenticated users.
        """
        table_exists = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='uploaded_docs'"
        ).fetchone()
        if not table_exists:
            return
        count = conn.execute("SELECT COUNT(*) FROM uploaded_docs").fetchone()[0]
        already_done = conn.execute(
            "SELECT COUNT(*) FROM legacy_quarantine WHERE source_table='uploaded_docs'"
        ).fetchone()[0]
        if count > 0 and already_done == 0:
            rows = conn.execute("SELECT * FROM uploaded_docs").fetchall()
            now = utc_now_iso()
            for r in rows:
                conn.execute(
                    "INSERT INTO legacy_quarantine (source_table, legacy_id, payload, quarantined_at) VALUES (?, ?, ?, ?)",
                    ("uploaded_docs", str(r["id"]) if "id" in r.keys() else "", str(dict(r)), now),
                )
            logger.info("Quarantined %d legacy v2 uploaded_docs records pending migration review", len(rows))

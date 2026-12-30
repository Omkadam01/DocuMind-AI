# Security & Privacy — DocuMind AI v3.0.0

## Privacy Notice
- Uploaded documents and derived page/chunk text are stored inside the deployment's configured `DATA_DIR` scoped to your user ID.
- When you submit a question, Research Studio analysis, or Study Studio request, **only the relevant retrieved excerpts** (and optional query context) are transmitted to the configured external LLM provider (**Groq**) to generate a response.
- Optional DuckDuckGo web search transmits only the search query when enabled.
- Users may delete individual documents or entire workspaces at any time, which cascades removal of DB records, chunks, pages, artifacts, and stored files.

## Implemented Controls
1. **Authentication**: Salted PBKDF2-HMAC-SHA256 password hashing (120,000 iterations). Bearer tokens stored hashed (SHA-256) in SQLite with expiration TTL.
2. **Ownership Isolation**: Every read/write/delete/preview/export query scopes records by `owner_id == current_user.id`. Verified by automated cross-user access denial tests.
3. **Legacy Data Quarantine**: Unowned v2 `uploaded_docs` rows are archived to `legacy_quarantine` instead of being exposed to new users.
4. **Upload Hardening**: Extension allowlist, magic-byte checks, file size/count/page caps, filename sanitization, and `ensure_within_dir` path traversal checks.
5. **No Pickle**: Zero `pickle` deserialization anywhere in the codebase.
6. **Prompt Injection Boundaries**: System instructions are separated from untrusted document/web content using explicit XML-style tags.
7. **CORS & Security Headers**: Restricted `CORS_ORIGINS` allowlist; `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy`.
8. **Rate Limiting**: Thread-safe sliding-window per-user / per-IP limits on auth, upload, and chat routes.

## Honest Scope Disclaimers
DocuMind AI v3.0.0 is designed for personal, academic, and portfolio production use on single-node SQLite deployments. It does **not** claim SOC 2, HIPAA, GDPR enterprise certification, KMS envelope encryption, or multi-region high-availability guarantees.

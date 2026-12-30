# Security Policy

## Reporting a Vulnerability

If you discover a security issue in DocuMind AI, please avoid posting secrets or exploit details publicly. Open a private security advisory on GitHub at `https://github.com/Omkadam01/DocuMind-AI/security/advisories/new` or contact the maintainer directly.

## Security Architecture Summary (v3.0.0)

- **Authentication**: Accounts use salted PBKDF2-HMAC-SHA256 password hashing (120,000 iterations). Bearer tokens are cryptographically random and stored only as SHA-256 hashes in SQLite.
- **Authorization & Isolation**: Every session, document, page preview, file download, and artifact query enforces `owner_id == current_user.id`. Unowned legacy v2 rows are quarantined in `legacy_quarantine`.
- **Upload Safety**: Allowed formats (`.pdf`, `.docx`, `.txt`, `.md`) are verified by extension, magic bytes, file size, page count, and sanitized filenames. All file paths are resolved inside `DATA_DIR/uploads/`.
- **No Untrusted Pickle**: Vector/chunk persistence uses SQLite and JSON — pickle deserialization is never used.
- **Prompt Injection Defense**: System instructions are separated from untrusted document/web context using explicit `<document_context>` and `<web_context>` tags with defensive rules.
- **CORS & Headers**: Production CORS uses an explicit origin allowlist (`CORS_ORIGINS`), and responses include `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, and `Referrer-Policy`.
- **Secrets**: Never commit `.env` files, `GROQ_API_KEY`, or `DOCUMIND_SECRET_KEY`.

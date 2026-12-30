# API Reference — DocuMind AI v3.0.0

Interactive OpenAPI / Swagger documentation is served live at `/docs`.

All workspace, document, chat, studio, and artifact endpoints require `Authorization: Bearer <token>`.

## Health & Diagnostics
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/` | No | Service name, version, docs link |
| `GET` | `/health` | No | Liveness probe, version, `llm_configured`, retrieval backend |
| `GET` | `/ready` | No | Readiness probe verifying SQLite and storage access |
| `GET` | `/models` | No | Supported Groq model catalog |

## Authentication
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/auth/register` | Create user account (`email`, `password` >= 8 chars, `display_name`) |
| `POST` | `/auth/login` | Authenticate and receive bearer token |
| `POST` | `/auth/guest` | Create isolated guest workspace user |
| `POST` | `/auth/demo` | Create isolated demo workspace preloaded with 2 original sample PDFs |
| `GET` | `/auth/me` | Return current authenticated user profile |
| `POST` | `/auth/logout` | Revoke current bearer token |

## Workspaces (Sessions)
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/sessions/create` | Create new workspace |
| `GET` | `/sessions` | List caller's workspaces (`?include_archived=false`) |
| `PATCH` | `/sessions/{id}` | Update `name`, `group_name`, `pinned`, `archived`, `chat_mode` |
| `PATCH` | `/sessions/{id}/rename` | Backward-compatible rename endpoint |
| `DELETE` | `/sessions/{id}` | Delete workspace, messages, chunks, artifacts, and stored files |
| `GET` | `/sessions/{id}/messages` | Retrieve persisted message history with citations |

## Documents
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/sessions/{id}/upload` | Multipart upload (`.pdf`, `.docx`, `.txt`, `.md`) with validation & SHA-256 dedup |
| `GET` | `/sessions/{id}/documents` | List documents in workspace |
| `PATCH` | `/documents/{id}` | Rename display name, update tags or collection |
| `DELETE` | `/documents/{id}` | Delete document, chunks, pages, and retained file |
| `POST` | `/documents/{id}/reindex` | Re-parse and re-chunk from retained original file |
| `GET` | `/documents/{id}/pages` | Retrieve page-by-page extracted text for Evidence Inspector |
| `GET` | `/documents/{id}/file` | Serve retained original file inline for PDF preview |

## QA & Streaming
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/ask` | Non-streaming grounded QA across all 5 chat modes |
| `POST` | `/ask/stream` | True SSE stream emitting `status`, `citations`, `token`, `done`, `error` |

## Research Studio, Study Studio & Artifacts
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/research/run` | Run `summary`, `compare`, `findings`, `contradictions`, `methodology`, `gaps`, or `table` |
| `POST` | `/study/generate` | Generate `flashcards`, `quiz`, `definitions`, or `notes` |
| `GET` | `/sessions/{id}/artifacts` | List saved artifacts |
| `POST` | `/artifacts` | Create artifact |
| `PATCH` | `/artifacts/{id}` | Edit artifact title/content |
| `DELETE` | `/artifacts/{id}` | Delete artifact |
| `GET` | `/artifacts/{id}/export?format=` | Export as `md`, `txt`, `csv`, `pdf`, or `docx` |

# Security and Responsible AI Policy — Compliance Shadow

## 1. Security Objectives
Compliance Shadow protects uploaded policy and business records, preserves verifiable regulatory evidence integrity, and prevents untrusted regulatory PDFs/web pages or AI-generated outputs from triggering unauthorized actions.

## 2. Database Configuration (SQLite Default)
- **Primary local/academic storage:** SQLite (`DATA_BACKEND=local`, `backend/.data/compliance.db`) with `PRAGMA foreign_keys=ON` and `PRAGMA journal_mode=WAL` enabled on every connection.
- Parameterized SQLAlchemy ORM queries and SQLite bindings are used exclusively; no string-interpolated SQL exists.

## 3. Core Controls
- **Authentication & Sessions:** HS256 JWT (`create_access_token` / `decode_access_claims`) with expiry (`8h`), unique `jti`, optional OIDC issuer/audience validation (`AUTH_ISSUER`, `AUTH_AUDIENCE`), and dev token minting disabled when `AUTH_REQUIRE_TOKEN=true`.
- **Authorization (RBAC + Tenant Isolation):** Scoped tenant filtering (`organisation_id`) on every record/finding query plus role enforcement (`viewer`, `analyst`, `reviewer`, `admin`):
  - `viewer`: read rules, findings, retention policy
  - `analyst`: upload documents, trigger repo scans, read audit logs
  - `reviewer`: record approve/reject/amend decisions
  - `admin`: trigger retention purge and SQLite backup/restore verification
- **Secrets:** Environment variables / git-ignored `.env` only (`.env.example` contains blanks). Secret redaction runs across all scanner outputs.
- **Transport & Security Headers:** External HTTP clients verify TLS certificates via `certifi` / system CA bundle (no `verify=False`). HTTP responses include `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`, `Cache-Control: no-store`, and `Strict-Transport-Security` on HTTPS.
- **Uploads:** Strict extension allowlist (`.pdf`, `.docx`, `.txt`, `.md`, `.csv`, `.json`, `.log`), 10 MB cap, magic-byte signature verification (`%PDF-`, `PK\x03\x04`), ZIP-bomb entry/size caps (`<= 500` entries, `<= 50 MB` uncompressed), XXE (`<!ENTITY`/`<!DOCTYPE`) rejection, VBA macro blocking (`vbaProject.bin`), PDF active payload screening (`/JavaScript`, `/Launch`, `/OpenAction`), and executable/NUL-byte blocking.
- **Audit Logging:** Immutable `SourceDocument` + `DocumentVersion`, `LangSmithRun` (model/mode, prompt version, rules considered, security scan metadata), and `ReviewDecision` (`reviewer_id`, timestamp, note) exposed via `GET /api/v1/admin/audit`.
- **Retention & Deletion:** Uploaded policy documents and business records default to `UPLOAD_RETENTION_DAYS=30` (`POST /api/v1/admin/retention/purge`) while preserving statutory rules and review audit history (`AUDIT_RETENTION_DAYS=365`).
- **Backups & Restoration:** Online SQLite backups via `sqlite3.Connection.backup()` accompanied by `.sha256` checksum manifests and automated restoration + `PRAGMA integrity_check` verification (`POST /api/v1/admin/backup/verify`).
- **Dependency Scanning & Patch SLA:** `pip check` and `npm audit --audit-level=high` run in CI (`.github/workflows/ci.yml`). Critical vulnerabilities are patched within 72 hours; high within 7 days.

## 4. AI-Specific Controls
- Untrusted input guard (`backend/app/agents/prompt_guard.py`) detects and neutralizes instruction overrides, role hijacks, compliance spoofing, secret exfiltration, and delimiter spoofing in PDFs, web text, and policy uploads, and wraps untrusted data in `<untrusted_data>` tags.
- Agent tools are strictly limited to an explicit `{"read", "compute"}` allowlist (`BANNED_TOOL_CATEGORIES = {"shell", "network-write", "repo-write"}`).
- LLM outputs are validated against Pydantic v2 schemas; numeric thresholds are checked deterministically in code (`document_check.py`).
- Independent Verifier (`verifier.py`) drops/flags any claim missing `source_url`, location (`clause_reference`/`page`/`file_path`), `rule_version`, or confidence, ensuring a `0.0%` unsupported-claim pass rate.
- Low-confidence, conflicting, or prompt-injected inputs are escalated with `requires_human_review=True`.

## 5. Privacy, Test Data & Responsible Use
- The prototype ships exclusively with synthetic organisational/policy fixtures (`ORG001`, synthetic sample PDFs). Any real organisational onboarding requires explicit authorization, field minimization, RBAC enforcement, and configured retention/deletion windows.
- **Disclaimer:** Compliance Shadow is a decision-support tool. Machine-generated screening does not guarantee legal compliance, replace qualified legal counsel, or certify compliance. Every finding requires human review.

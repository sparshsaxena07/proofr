# Proofr

AI-powered founder discovery and personalized cold-email outreach platform.

## Architecture Overview

Proofr is structured as a decoupled monorepo with separate frontend, backend, and database services:

- **Frontend (`frontend/`)**: React + Vite (JavaScript) single-page application using `react-router-dom`. Communicates with the backend via `VITE_API_BASE_URL`.
- **Backend (`backend/`)**: Python + FastAPI service using Pydantic v2 for validation/settings, SQLAlchemy 2.0 Async (`asyncpg`) for non-blocking PostgreSQL access, and Alembic for schema migrations.
- **Database (`docker-compose.yml`)**: PostgreSQL 16 running in Docker with persistent volume storage and `pg_isready` health checks.

---

## Prerequisites

- Docker & Docker Compose
- Python 3.11+
- Node.js 20+ and npm

---

## 1. Environment Configuration

Copy each `.env.example` to `.env` and replace placeholder values (never commit `.env` files):

```powershell
Copy-Item .env.example .env
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env
```

Ensure `DATABASE_URL` (and `TEST_DATABASE_URL` for `pytest`) in `backend/.env` match your PostgreSQL credentials.

---

## 2. Start PostgreSQL 16 & Apply Migrations

From `proofr/`:

```powershell
docker compose up -d
docker compose ps
```

From `proofr/backend/`:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
```

---

## 3. Run the Backend & Automated Tests

From `proofr/backend/`:

```powershell
# Start FastAPI server (Swagger UI at http://localhost:8000/docs)
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Run pytest suite (uses TEST_DATABASE_URL if set)
.\.venv\Scripts\python.exe -m pytest -v
```

---

## 3b. Run the Frontend (React + Vite)

From `proofr/frontend/`:

```powershell
npm install
npm run dev      # Starts Vite dev server at http://localhost:5173
npm run build    # Creates production bundle in dist/
npm test         # Runs Vitest component and integration tests
```

Frontend architecture (`proofr/frontend/src/`):
- `components/layout/`: Responsive `Sidebar` and `AppLayout` shell (`Overview`, `Startups`, `Founders`, `Email Database`, `Import Data`, `Settings`).
- `components/common/` & `components/ui/`: `Modal`, `ConfirmDialog`, `Pagination`, `ErrorBanner`, `EmptyState`, `LoadingSpinner`, `Badge`, `Button`, `Card`, `CompletenessBar`.
- `features/`: Feature-scoped modals and visualizations (`dashboard/`, `startups/`, `founders/`, `emails/`).
- `pages/`: Route views wired via `react-router-dom`.
- `services/`: Centralized Axios client (`apiClient.js`) reading `VITE_API_BASE_URL` and domain API modules.
- Note for Windows Application Control environments: `package.json` configures `rollup` override to `@rollup/wasm-node` so Vite and Vitest run without native `.node` binary load blocks.

---

## 4. Research & Data Enrichment Workflow

Proofr separates **ingestion**, **manual enrichment**, and **email verification** to preserve provenance and prevent false confidence:

1. **Ingestion (`pending`)**: Seed datasets or CSV uploads import startups and founders with `research_status = "pending"`, preserving accelerator `batch`, `company_linkedin_url`, and `source_urls` without fabricating missing fields.
2. **Research States**:
   - `pending`: Newly imported or unresearched record.
   - `in_progress`: Actively being researched/enriched.
   - `completed`: Enrichment fields verified and complete.
   - `needs_review`: Flagged for manual verification or ambiguity resolution.
3. **Manual Enrichment**: Use `PATCH /api/startups/{startup_id}` and `PATCH /api/founders/{founder_id}` to populate official website, company/founder LinkedIn URLs, industry, description, location, designation, bio, education, experience, skills, `source_urls`, and `research_status`. Every response includes `missing_fields` and `completeness_score`.
4. **Email Discovery vs. Verification**:
   - Use `POST /api/founders/{founder_id}/emails` to add discovered emails with `discovery_method`, `discovery_source_url`, and `discovered_at`.
   - Use `PATCH /api/founders/{founder_id}/emails/{email_id}` to record verification checks (`domain_mx_checked`, `has_mx_records`, `mailbox_verified`, `is_catch_all`, `verification_notes`).
   - **Important**: DNS/MX checks only confirm that a domain accepts email. Both Pydantic validation and a PostgreSQL check constraint forbid setting `mailbox_verified = true` when `verification_status = "domain_mx_valid"`.

---

## 5. API Endpoints

Interactive OpenAPI / Swagger docs are served at `GET /docs`.

### Health & Dashboard
- `GET /health` — Verifies live PostgreSQL connectivity (`SELECT 1`).
- `GET /api/dashboard/summary` — Returns totals, research workflow counts (`pending`, `in_progress`, `completed`, `needs_review`), verified vs. unverified email counts, and missing-data metrics.

### Startups (`/api/startups`)
- `GET /api/startups` — Paginated list (`page`, `limit`) with filters: `search`, `industry`, `location`, `batch` (accelerator batch), `research_status`.
- `GET /api/startups/{startup_id}` — Returns full startup details, `missing_fields`, `completeness_score`, and nested `founders`.
- `POST /api/startups` — Creates a startup, normalizing `name`, domain, and `company_linkedin_url` (`409` on duplicate).
- `PATCH /api/startups/{startup_id}` — Enriches/updates startup fields and research status (`409` on uniqueness conflict).
- `DELETE /api/startups/{startup_id}` — Safe deletion; returns `409` if `outreach` history references the startup.
- `POST /api/startups/import` — Multipart CSV upload (`file`) importing startups, founders, and optional emails idempotently.

### Founders & Emails (`/api/founders`)
- `GET /api/founders` — Paginated list (`page`, `limit`) with filters: `search`, `startup_id`, `designation`, `research_status`.
- `GET /api/founders/{founder_id}` — Returns full founder details, startup summary, emails, `missing_fields`, and `completeness_score`.
- `POST /api/founders` — Creates a founder for an existing `startup_id` (`404` if startup missing, `409` on duplicate founder/LinkedIn).
- `PATCH /api/founders/{founder_id}` — Enriches/updates founder fields (designation, LinkedIn, bio, education, experience, skills, source URLs, research status).
- `DELETE /api/founders/{founder_id}` — Safe deletion; returns `409` if `outreach` history references the founder.
- `GET /api/founders/{founder_id}/emails` — Lists `founder_emails` with separated `discovery` and `verification` metadata.
- `POST /api/founders/{founder_id}/emails` — Manually adds a founder email (`409` on duplicate `(founder_id, email)`).
- `PATCH /api/founders/{founder_id}/emails/{email_id}` — Updates verification status and MX/mailbox check metadata.

### Generated Emails (`/api/generated-emails`)
- `GET /api/generated-emails` — Lists generated drafts.
- `POST /api/generated-emails/generate` — Generates a factual, reviewable draft with Groq using profile, founder, startup, and optional match data.
- `GET /api/generated-emails/{draft_id}` — Retrieves a draft.
- `PATCH /api/generated-emails/{draft_id}` — Saves user edits to subject/body.
- `POST /api/generated-emails/{draft_id}/regenerate` — Explicitly regenerates a draft.
- `POST /api/generated-emails/{draft_id}/approve` — Marks a draft approved; it does not send email.

Groq generation is backend-only and restricted to the allowlisted `openai/gpt-oss-120b` model. Set `GROQ_API_KEY`, `GROQ_MODEL`, and `GROQ_MAX_OUTPUT_TOKENS` in `backend/.env`. The account must remain on Groq's Free plan; application checks cannot guarantee billing status. Missing credentials, unsupported models, quota/rate limits, timeouts, and malformed provider output return explicit errors without provider fallback.

### Gmail Compose and outreach tracking (`/api/gmail`)

Gmail Compose is the primary email handoff in the guided workflow. Proofr generates, lets the user edit, and requires approval for a draft, then opens a pre-filled Compose window in the user's Gmail account. Opening Compose does **not** mean the email was sent; the user must review and send it from Gmail.

- `GET /api/gmail/send-preview/{draft_id}` — Validates an approved draft, the selected founder email record, and the optional configured demo recipient.
- `POST /api/gmail/compose-opened/{draft_id}` — Records a Compose handoff as `queued` after the user explicitly opens the draft.
- `GET /api/gmail/history` — Lists Proofr outreach records with founder, startup, recipient, subject, date, status, and failure details.

The outreach lifecycle is:

1. **Draft generated** — a reviewable draft is created.
2. **Draft approved** — the user approves the edited draft.
3. **Gmail Compose opened (`queued`)** — Proofr opens the encoded Compose URL and records the actual recipient used.
4. **Sent** — only recorded when independently confirmed through a reliable provider mechanism. Opening Compose alone never changes a record to `sent`.

#### Safe demo mode

Keep demo mode enabled for the submission/demo configuration:

```env
OUTREACH_DEMO_MODE=true
OUTREACH_DEMO_RECIPIENT_EMAIL=the-test-inbox-you-control@example.com
```

When `OUTREACH_DEMO_MODE=true`, real founder addresses are rejected by the backend. After selecting a founder and generating/approving a draft, the user must explicitly select **Use configured test inbox** in the delivery-recipient control. Proofr keeps the selected founder as the founder identity, does not silently replace the address, and records the configured test inbox as the actual outreach recipient. If the test inbox is not configured, the Compose handoff is blocked with an error.

The legacy OAuth connection and API-send implementation remains isolated for compatibility and is not required for the primary journey. If it is used separately, configure a Google Cloud OAuth **Web application** with the local redirect URI `http://localhost:8000/api/gmail/oauth/callback`, plus `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_OAUTH_REDIRECT_URI`, `FRONTEND_URL`, and `GMAIL_TOKEN_ENCRYPTION_KEY`. OAuth credentials remain backend-only and encrypted with Fernet; they are not needed for Gmail Compose.

#### End-to-end demo

1. Start PostgreSQL, apply migrations, and start the backend and frontend.
2. Confirm `OUTREACH_DEMO_MODE=true` and set `OUTREACH_DEMO_RECIPIENT_EMAIL` to an inbox you control.
3. Create/review a profile and run founder discovery.
4. Save a founder match, generate a draft, edit it, and approve it.
5. Select the founder email record so Proofr knows which founder identity the draft concerns.
6. Explicitly choose **Use configured test inbox** as the delivery recipient.
7. Review the recipient, subject, and body, then choose **Open draft in Gmail**.
8. Confirm the outreach history shows **Gmail compose opened** / `queued`, not `sent`.

---

## 6. Seed CSV Import (API & CLI)

Place the source CSV in `proofr/backend/data/` and import via `POST /api/startups/import` or the CLI script:

```powershell
Set-Location c:\Users\hp\OneDrive\Desktop\proj\cold-email\proofr\backend
.\.venv\Scripts\python.exe -m scripts.import_seed_csv data\<your_seed_file>.csv
```

Expected CSV columns:

```text
startup_name,batch,company_linkedin_url,website,industry,description,location,founder_name,designation,founder_linkedin_url,source_url,email
```

### Transaction Management
The CSV importer uses **row-level savepoint transactions** (`async with db.begin_nested():`) inside a single request session. Each row is validated before any database write, and if a row fails validation or hits a constraint, only that row's savepoint rolls back and is recorded in `failed_rows` (`row_number`, `reason`). Valid rows commit cleanly without partial or corrupted writes.

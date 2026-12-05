# Distill

Full-stack web application where an authenticated user submits **10 texts (150–250 words each)** and receives one holistic AI-generated analysis strictly capped at **≤100 words** (covering core synthesis, sentiment/tone, contradictions/gaps, and an actionable takeaway), with full submission history.

- **Backend API (Render):** `https://distill-h37u.onrender.com`
- **Swagger / OpenAPI Docs:** `https://distill-h37u.onrender.com/docs`
- **Frontend UI (Vercel):** `https://distill-tau-sand.vercel.app/new` *(set `BACKEND_URL=https://distill-h37u.onrender.com` in Vercel)*

---

## Architecture

```mermaid
flowchart LR
  B["Browser (Next.js App Router)"] -->|"Same-origin /api/* + httpOnly cookie"| P["Next.js Rewrite Proxy (Vercel)"]
  P -->|"HTTPS"| API["FastAPI API (Render)"]
  API -->|"/auth/v1/* (GoTrue)"| SA["Supabase Auth"]
  API -->|"/rest/v1/* + RPC"| DB["Supabase Postgres"]
  API -->|"generate_content (≤100 words)"| AI["Google Gemini Flash"]
```

### Key Design Decisions
- **100-word guarantee:** Enforced in three layers — system prompt target (75–90 words, single paragraph), `max_output_tokens=200`, and deterministic code truncation (`word_utils.truncate_to_words` preferring a sentence boundary `>= 50` words, otherwise hard-cutting at `100`), backed by a Postgres `CHECK (word_count <= 100)` constraint.
- **Same-origin `httpOnly` cookie:** FastAPI proxies `/auth/signup`, `/auth/login`, and `/auth/logout` to Supabase Auth and stores the JWT in an `HttpOnly; SameSite=Lax` cookie. Next.js `rewrites()` proxies `/api/*` to Render so cross-site cookie issues (e.g., Safari) are avoided.
- **Atomic persistence via RPC:** `POST /submissions` calls `public.create_submission_with_analysis(...)` in Supabase Postgres so `submissions`, 10 `submission_items`, and `analyses` are committed in a single transaction. If Gemini fails (`503`/`504`), nothing is saved and client `localStorage` drafts are preserved.
- **Caching & abuse protection:** Texts are whitespace-normalized and SHA-256 hashed (`content_hash`); exact repeats reuse the cached analysis without calling Gemini. `POST /submissions` is rate-limited per user via `slowapi` (default `5/hour`), and other users' submission IDs return `404` (never `403`).

---

## Database Schema

SQL migrations live in [`backend/migrations/`](backend/migrations/):
1. [`001_initial_schema.sql`](backend/migrations/001_initial_schema.sql) — tables, `CASCADE` foreign keys, `CHECK` constraints, and indexes.
2. [`002_rpc_create_submission.sql`](backend/migrations/002_rpc_create_submission.sql) — atomic `create_submission_with_analysis` Postgres RPC.
3. [`003_add_username.sql`](backend/migrations/003_add_username.sql) — optional `username` column on `public.users`.
4. [`004_add_analysis_title.sql`](backend/migrations/004_add_analysis_title.sql) — `title` column on `public.analyses` + updated RPC.
5. [`005_add_analysis_genre.sql`](backend/migrations/005_add_analysis_genre.sql) — `genre` column on `public.analyses` + updated RPC.

```mermaid
erDiagram
  users ||--o{ submissions : "has many"
  submissions ||--|{ submission_items : "contains 10"
  submissions ||--|| analyses : "produces 1"

  users {
    uuid id PK
    varchar email UK
    varchar username
    timestamptz created_at
  }
  submissions {
    uuid id PK
    uuid user_id FK
    varchar content_hash
    timestamptz created_at
  }
  submission_items {
    uuid id PK
    uuid submission_id FK
    int position "CHECK 1..10"
    text content
    int word_count "CHECK 150..250"
  }
  analyses {
    uuid id PK
    uuid submission_id FK "UNIQUE"
    varchar title
    varchar genre
    text analysis_text
    int word_count "CHECK <= 100"
    varchar model_used
    timestamptz created_at
  }
```

---

## Environment Variables

Copy `.env.example` to `.env` (repo root) and `frontend/.env.local`. Never commit secrets.

| Variable | Where | Required | Description |
|---|---|---|---|
| `SUPABASE_URL` | Backend | Yes | Supabase project URL (`https://<ref>.supabase.co`) |
| `SUPABASE_ANON_KEY` | Backend | Yes | Supabase `anon` public key (for `/auth/v1/*`) |
| `SUPABASE_SERVICE_ROLE_KEY` | Backend | Yes | Supabase `service_role` key (for `/rest/v1/*` + RPC) |
| `COOKIE_SECURE` | Backend | Yes | `false` for local HTTP, `true` in production HTTPS |
| `GEMINI_API_KEY` | Backend | Yes | Google AI Studio primary API key |
| `GEMINI_API_KEYS` | Backend | No | Comma-separated fallback Gemini API keys |
| `GEMINI_MODEL` | Backend | Yes | Primary model ID (default `gemini-3.5-flash-lite`) |
| `GEMINI_FALLBACK_MODELS` | Backend | No | Comma-separated fallback model IDs (default `gemini-3.7-flash,gemini-3.8-flash,gemini-3.5-flash,gemini-3.6-flash`) |
| `GEMINI_RATE_LIMIT_COOLDOWN_SECONDS` | Backend | No | Per-model cooldown after `429` (default `60`) |
| `AI_TIMEOUT_SECONDS` | Backend | No | Per-attempt AI timeout in seconds (default `20`) |
| `RATE_LIMIT_SUBMIT` | Backend | No | Per-user submit rate limit (default `5/hour`) |
| `FRONTEND_ORIGIN` | Backend | Yes | Allowed CORS origin (e.g. `http://localhost:3000` or Vercel URL) |
| `BACKEND_URL` | Frontend | Yes | Target URL for Next.js `/api/*` rewrites |

---

## Local Setup

### 1. Supabase (Database & Auth)
1. In **Supabase → SQL Editor**, run `backend/migrations/001_initial_schema.sql` through `005_add_analysis_genre.sql` in order.
2. In **Supabase → Authentication → Providers → Email**, disable **Confirm email** so signup returns an active session immediately.

### 2. Backend (FastAPI)
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
- Swagger UI: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`

### 3. Frontend (Next.js)
```bash
cd frontend
npm install
echo BACKEND_URL=http://localhost:8000 > .env.local
npm run dev
```
- App URL: `http://localhost:3000`

---

## Tests & Lint

```bash
# Backend unit & integration tests (mocked Supabase & Gemini)
cd backend
pytest -v

# Frontend lint & production build
cd frontend
npm run lint
npm run build
```

---

## Known Limits & Assumptions

- **Assumptions:** Word count uses whitespace splitting (`text.trim().split(/\s+/)`) on both frontend and backend, accepting 150–250 words per box. If the AI call fails, nothing is stored and client drafts remain in `localStorage`.
- **Cold start:** Render's free tier sleeps after inactivity (~50s wake-up); the frontend fires a silent `/api/health` warm-up ping on `/login` and `/new` mount.
- **Free-tier quotas:** Subject to Google Gemini free-tier RPM/TPM limits.

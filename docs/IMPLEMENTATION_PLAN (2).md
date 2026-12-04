# Text Analyzer App — Implementation Plan

Round 1 Dev Assignment (Techmiss3). Goal: logged-in user submits 10 texts (150–250 words each) → gets one AI analysis (≤100 words) → can view history.

---

## 1. Stack

| Layer | Choice | Why |
|---|---|---|
| Frontend | Next.js (App Router) + TypeScript + Tailwind + shadcn/ui | Fast build, polished UI, easy Vercel deploy |
| Backend | FastAPI (Python) | Auto Swagger at `/docs`, Pydantic validation |
| Database | Supabase Postgres (plain Postgres) | Free, relational, FK + constraints |
| ORM / migrations | SQLAlchemy 2 + Alembic | Migration files = schema deliverable |
| AI | Gemini Flash (free tier); Groq as fallback | Free key, fast. Model name in env var |
| Auth | Own JWT in httpOnly cookie + argon2 (`pwdlib`) | Shows real auth work; safer than localStorage; avoids bcrypt 72-byte limit |
| Hosting | Vercel (UI) + Render (API) | Both free |
| Bonus | slowapi (rate limit), pytest, Docker, content-hash cache | Cheap bonus points |

**Cookie trick:** Vercel and Render are different domains → cross-site cookies break (esp. Safari). Use Next.js `rewrites` (`BACKEND_URL` env var) to proxy `/api/*` to Render so the browser sees one origin. Use `COOKIE_SECURE=false` for local HTTP dev and `true` in production.

---

## 2. Architecture

```
Browser (Next.js on Vercel)
   │  same-origin /api/*  (rewrite proxy, httpOnly JWT cookie)
   ▼
FastAPI (Render)
   ├─ routers/   auth.py, submissions.py
   ├─ services/  ai_service.py, word_utils.py
   ├─ core/      config.py, security.py, deps.py
   ├─ models/    SQLAlchemy tables
   └─ schemas/   Pydantic request/response
   │                    │
   ▼                    ▼
Supabase Postgres    Gemini API
```

**Submit flow**
1. Validate JWT (cookie) via `get_current_user`
2. Validate 10 items, each 150–250 words (and max char guard, e.g. 10,000 chars)
3. Per-user rate-limit check (`slowapi` keyed by `user_id`)
4. Compute `content_hash` (SHA-256 of normalized 10 texts); if a cached analysis exists, reuse `analysis_text` + `model_used` without calling Gemini
5. Otherwise call Gemini (timeout 20s, 1 retry with backoff)
6. Enforce ≤100 words in code
7. Save submission + items + analysis in **one transaction**
8. Return analysis

If the AI fails: nothing saved, API returns 503/504, UI keeps the `localStorage` drafts.

---

## 3. Database schema

```
users(id UUID PK, email UNIQUE, password_hash, created_at)

submissions(id UUID PK, user_id FK→users ON DELETE CASCADE,
            content_hash, created_at)

submission_items(id UUID PK, submission_id FK CASCADE, position, content, word_count,
                 UNIQUE(submission_id, position),
                 CHECK position BETWEEN 1 AND 10,
                 CHECK word_count BETWEEN 150 AND 250)

analyses(id UUID PK, submission_id FK UNIQUE CASCADE, analysis_text, word_count,
         model_used, created_at,
         CHECK word_count <= 100)
```

- Indexes: `submissions(user_id, created_at DESC)` (history) and `submissions(content_hash)` (cache lookup)
- `content_hash` = SHA-256 of all 10 texts → enables bonus "cache repeated analyses"
- `UNIQUE` on `analyses.submission_id` → 1:1
- Export ER diagram (dbdiagram.io) to `docs/schema.png`

---

## 4. API design

| Endpoint | Auth | Success | Errors |
|---|---|---|---|
| `POST /auth/signup` | no | 201 (sets cookie) | 409 duplicate, 422 invalid |
| `POST /auth/login` | no | 200 (sets cookie) | 401 |
| `POST /auth/logout` | yes | 204 (clears cookie) | 401 |
| `GET /auth/me` | yes | 200 (`id, email, created_at`) | 401 |
| `POST /submissions` | yes | 201 (`id, created_at, analysis`) | 401, 422, 429, 503/504 |
| `GET /submissions` | yes | 200 (`items, total, limit, offset`) | 401 |
| `GET /submissions/{id}` | yes | 200 (submission + 10 ordered items + analysis) | 401, 404 |
| `GET /health` | no | 200 | — |

- Response models + example payloads → complete Swagger at `/docs`
- Return 404 (not 403) for other users' submissions — no ID leak
- Normalize emails (`strip().lower()`) on signup and login

---

## 5. The 100-word guarantee

1. Prompt: explicitly request **themes, tone, and key takeaways** in **max 80 words, plain text, no markdown**
2. `max_output_tokens ≈ 200` (leaves room to finish sentences cleanly before code truncation)
3. Code: `words = text.split()`. If > 100 → cut to last full sentence within 100 words. No sentence boundary → hard cut at 100.
4. Store real `word_count`; DB CHECK `<= 100`
5. One shared word-count definition (`text.trim().split(/\s+/)`) on frontend and backend

---

## 6. UI / UX style (source of truth: `DESIGN.md`)

- **Look:** Minimalist Ink — clean, quiet, generous whitespace, borders first (shadows only on floating layers like dialogs/toasts)
- **Palette:** monochrome ink-on-paper neutrals + sharp teal accent (OKLCH); light and dark mode
- **Fonts:** `Newsreader` (display/analysis), `Plus Jakarta Sans` (UI/body), `JetBrains Mono` (`tabular-nums` counters)
- **Pages:** `/` (redirect to `/new` or `/login`), `/login`, `/signup`, `/new`, `/result/[id]`, `/history`

**Input screen (`/new`)**
- 10 textareas, 2-column grid desktop / 1-column mobile
- Live counter chip per box: grey < 150, **green 150–250**, red > 250 (`aria-live="polite"`)
- Sticky bar: "6/10 ready" + progress bar
- Submit disabled until all 10 valid (with clear reason)
- Autosave drafts to `localStorage`; restore on reload and after AI failure
- "Fill sample text" button (fast reviewer testing)

**Result (`/result/[id]`):** large analysis card (`max-w-prose`), word badge, model name, date, copy button, links to New & History

**History (`/history`):** card list (date + first ~15 words of analysis + word badge), pagination

**States & Accessibility**
- Loading: skeletons + "Analyzing…" overlay (`role="status"`, focus trapped)
- Error: inline alert with Retry
- Empty: short message + "Create your first analysis" CTA
- Feedback: toasts for success/failure
- Explicit `<label>` + `aria-describedby` errors + full keyboard path + 44×44px mobile touch targets

**Responsive:** mobile-first; navbar collapses to menu

---

## 7. Step-by-step plan (3 days)

### Day 1 — Backend
1. Init repo, folders, `.gitignore`, `.env.example`
2. Supabase project → pooled connection string
3. Models + Alembic migration
4. Auth: signup/login/logout/me, hashing, JWT cookie, `get_current_user`, optional seed user script
5. `word_utils` + `ai_service` (timeout, retry, truncation) + unit tests (mocked Gemini)
6. Submissions endpoints, per-user rate limit, content-hash cache, error handlers
7. Verify everything in `/docs`

### Day 2 — Frontend
1. Next.js + Tailwind + shadcn; API proxy rewrite
2. Auth pages + route protection (middleware)
3. Input screen with validation + counters
4. Result + history pages
5. Loading / error / empty states; responsive + dark mode pass

### Day 3 — Ship
1. Deploy API to Render (`uvicorn app.main:app --host 0.0.0.0 --port $PORT`)
2. Deploy UI to Vercel; set rewrite target
3. Full end-to-end test on live URL
4. README, ER diagram, Dockerfile, test polish
5. Send submission

---

## 8. Repo structure

```
text-analyzer/
├── backend/   app/  alembic/  tests/  Dockerfile  requirements.txt
├── frontend/  app/  components/  lib/
├── docs/      schema.png  architecture.png
├── AGENTS.md
├── README.md
└── .env.example
```

**Commits:** small, conventional (`feat(auth): add login`, `test: word truncation`). Aim for 20+.

---

## 9. Env vars (`.env.example`)

Backend:
```
DATABASE_URL=
JWT_SECRET=
JWT_EXPIRE_MINUTES=60
COOKIE_SECURE=true
GEMINI_API_KEY=
GEMINI_MODEL=gemini-2.5-flash
AI_TIMEOUT_SECONDS=20
RATE_LIMIT_SUBMIT=5/hour
FRONTEND_ORIGIN=
```

Frontend:
```
BACKEND_URL=http://localhost:8000
```

---

## 10. Gotchas

- Render free tier sleeps → ~50s cold start. Note in README; ping `/health` with UptimeRobot before review, and fire a silent `/api/health` warm-up on `/login` or `/new` mount.
- Supabase free projects pause when idle — check before submitting. Also use Supabase Session Pooler (`port 5432`) for Alembic migrations and handle PgBouncer transaction mode (`port 6543`) if used at runtime.
- Cookie flags: `HttpOnly`, `Secure` (`COOKIE_SECURE=true` in prod, `false` on localhost), `SameSite=Lax`, `path="/"`; set CORS `allow_credentials=True` with explicit `FRONTEND_ORIGIN`.
- `slowapi` rate limiting: key by authenticated `user_id` (not raw proxy IP behind Vercel/Render).
- Never commit `.env`; rotate any leaked key.
- Check current Gemini free-tier limits; keep model name configurable via `GEMINI_MODEL`.

---

## 11. README checklist

- [ ] Live URL, Swagger URL, repo link
- [ ] Local setup (backend + frontend) in copy-paste commands
- [ ] Env var table
- [ ] Architecture + ER diagram
- [ ] Design decisions (100-word guarantee, auth, schema)
- [ ] Known limits (cold start, free-tier rate limits)
- [ ] Test commands

---

## 12. Quick interview answers

| Question | Short answer |
|---|---|
| Why this stack? | FastAPI = auto-docs + validation. Next.js = fast polished UI. Postgres = relational integrity. |
| 100 words? | Prompt + token cap + code truncation + DB CHECK |
| Abuse protection? | Key server-side only, auth required, per-user rate limit, input caps, hash cache |
| 1M users? | Cursor pagination, indexes, archive/partition old rows, background queue for AI, Redis cache |
| AI slow/fails? | 20s timeout, 1 retry + backoff, 503/504, nothing partially saved, drafts kept client-side |
| Auth + tokens? | Argon2/bcrypt, JWT in httpOnly cookie (XSS-safe), short expiry, logout clears cookie |
| Another week? | Async job + streaming, refresh tokens, Playwright e2e, CI/CD, observability |

---

## 13. Draft 2-line assumptions note

> Word count is whitespace-split; texts of 150–250 words are accepted. If the AI call fails, nothing is saved and the user can retry; the Render free tier may take about a minute to wake.

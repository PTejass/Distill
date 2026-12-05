# Progress Log — Text Analyzer App

> Keep this log updated alongside checking off completed items in `docs/IMPLEMENTATION_PLAN_PHASED (1).md`.

## 2026-12-04

### Planning & Design System
- Reviewed [Round 1 Dev Assignment Text Analyzer App.pdf](Round%201%20Dev%20Assignment%20Text%20Analyzer%20App.pdf) and updated [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) and [IMPLEMENTATION_PLAN_PHASED (1).md](IMPLEMENTATION_PLAN_PHASED%20(1).md).
- Created [DESIGN.md](DESIGN.md) using `frontend-design-deslop` (Minimalist Ink direction, OKLCH light/dark tokens, `Newsreader` + `Plus Jakarta Sans` + `JetBrains Mono`) coordinated with `ui-ux-pro-max` (`nextjs` + `shadcn` patterns) and human-readable kebab-case ID/classname rules.
- Created `.gitignore` at repo root.

### Phase 1 — Foundation: repo, database, SQL migration (Done)
- Scaffolded `backend/`, `frontend/`, `docs/`, `CLAUDE.md`, `README.md`, and `.env.example`.
- Installed Python dependencies in `%LOCALAPPDATA%\techmissthree-venv` (from `backend/requirements.txt`).
- Implemented FastAPI app (`backend/app/main.py`) with `GET /health` and Swagger `/docs`.
- Implemented `backend/app/core/config.py`, `backend/app/core/db.py`, and SQLAlchemy models (`User`, `Submission`, `SubmissionItem`, `Analysis`) in `backend/app/models/tables.py`.
- Switched database schema delivery from Alembic to plain SQL (`backend/migrations/001_initial_schema.sql`), applied by user in Supabase SQL Editor.
- Verified `backend/tests/test_phase1_smoke.py` (`2 passed`).

### Phase 2 — Core + Auth API (Done)
- Switched auth architecture to **backend-proxied Supabase Auth** (GoTrue `/auth/v1/*` + `httpOnly` cookie + `public.users` sync, inspired by GreenDex).
- Implemented `backend/app/services/word_utils.py` (`count_words`, `truncate_to_words`) with TDD (`backend/tests/test_word_utils.py`, `6 passed`).
- Implemented `backend/app/services/supabase_auth.py` (`SupabaseAuthVerifier`), `backend/app/schemas/auth.py`, `backend/app/core/deps.py` (`get_current_user`, `sync_user_profile`), `backend/app/routers/auth.py` (`POST /auth/signup`, `POST /auth/login`, `POST /auth/logout`, `GET /auth/me`), and `CORSMiddleware` in `backend/app/main.py`.
- Verified full backend suite (`pytest -v`): **13 passed** (`test_phase1_smoke.py`, `test_word_utils.py`, `test_auth.py`).

### Organization
- Moved planning, design, and assignment PDF files into `docs/` and added progress-tracking rules to `AGENTS.md` and `docs/IMPLEMENTATION_PLAN_PHASED (1).md`.

### Phase 3 — AI Service + Submissions API (Done)
- Updated default `GEMINI_MODEL` to `gemini-3.5-flash-lite` after live API check showed `gemini-2.5-flash` deprecated for new users.
- Implemented `backend/app/services/ai_service.py` (`GeminiAnalysisService` with `max_output_tokens=200`, `temperature=0.3`, `AI_TIMEOUT_SECONDS`, 1 retry on timeout/5xx/429, `truncate_to_words(100)`, `AITimeoutError`/`AIUnavailableError`) + `backend/tests/test_ai_service.py` (`6 passed`).
- Implemented `backend/app/schemas/submission.py`, `backend/app/services/submission_service.py` (SHA-256 `content_hash` cache + atomic single-transaction insert), `backend/app/core/rate_limit.py` (per-user `slowapi` key), `backend/app/routers/submissions.py` (`POST /submissions`, `GET /submissions`, `GET /submissions/{id}`), exception handlers in `backend/app/main.py`, and `backend/Dockerfile`.
- Verified full backend suite (`pytest -v`): **25 passed** (`test_phase1_smoke.py`, `test_word_utils.py`, `test_auth.py`, `test_ai_service.py`, `test_submissions.py`).

### Phase 4 — Frontend Foundation + Auth UI (Done)
- Scaffolded `frontend/` with Next.js App Router, TypeScript, Tailwind CSS v4, and shadcn/ui (`button`, `input`, `textarea`, `card`, `badge`, `skeleton`, `sonner`, `dialog`, `dropdown-menu`, `sheet`, `progress`, `label`) + `zod`, `react-hook-form`, `@hookform/resolvers`, `lucide-react`.
- Applied `docs/DESIGN.md` Minimalist Ink OKLCH light/dark tokens in `frontend/app/globals.css` and loaded `Newsreader`, `Plus Jakarta Sans`, and `JetBrains Mono` in `frontend/app/layout.tsx`.
- Configured `/api/*` rewrite proxy in `frontend/next.config.ts`, `frontend/lib/api.ts`, and `frontend/lib/words.ts`.
- Implemented `(auth)/login`, `(auth)/signup`, `middleware.ts`, root `/` redirect, `(app)` layout + `Navbar` (with theme toggle, user menu, logout, and mobile `<Sheet>`), `loading.tsx`, and `error.tsx`.
- Verified `npm run build` in `frontend/` passes cleanly.

- **Phase 4:** Frontend foundation (`Next.js`, Tailwind, shadcn/ui, `DESIGN.md` OKLCH tokens, `/api/*` rewrite proxy) + Auth UI (`/login`, `/signup`, `middleware.ts`, Navbar) — done (`npm run build` passed).

### Architecture Update (Supabase PostgREST + RPC)
- Switched database access from SQLAlchemy/`DATABASE_URL` (TCP port 5432) to **Supabase PostgREST over HTTPS (`443`)** (`backend/app/services/supabase_rest.py`), matching GreenDex.
- Added atomic transaction RPC migration `backend/migrations/002_rpc_create_submission.sql` (`create_submission_with_analysis`) so submission + 10 items + analysis persist atomically.
- Removed SQLAlchemy (`db.py`, `models/`); verified full backend suite (`pytest -v`): **25 passed**.

### Next
- Run `backend/migrations/002_rpc_create_submission.sql` in Supabase SQL Editor and add `SUPABASE_SERVICE_ROLE_KEY` to `.env` & Render.
- **Phase 5 — Input, Result, and History Screens (Done):**
  - Created `frontend/lib/sample-texts.ts` (10 distinct sample texts, verified 150–157 words each) and `frontend/components/text-box-card.tsx` (auto-grow, `tabular-nums` counter chips, `aria-live="polite"`, inline blur/submit validation).
  - Implemented `frontend/app/(app)/new/page.tsx` (sticky command bar, `"X/10 ready"` progress, per-user `localStorage` autosave, `"Fill sample text"`, `"Clear"`, accessible `"Analyzing your texts…"` overlay, and 422/429/503/504 error handling).
  - Implemented `frontend/app/(app)/result/[id]/page.tsx` (`Newsreader` analysis spotlight, word/model/date badges, Copy button, collapsible 10 texts, 404/error states) and `frontend/app/(app)/history/page.tsx` (paginated list, skeletons, empty state, error retry).
  - Verified `npm run build` in `frontend/` passes cleanly.
- **Next (Phase 6 & 7):** Accessibility/responsive/slop-audit polish, then Vercel + Render deployment & README.

### Phase 6 — Polish: States, A11y, Responsive, Dark Mode & Slop-Audit (Done)
- Updated `backend/app/services/ai_service.py` with the high-precision single-paragraph synthesizer `SYSTEM_PROMPT` and verified `pytest -v` (**25 passed**) plus 3 live 10-paragraph Gemini evaluations (86, 80, and 68 words).
- Fixed all 3 React 19 `react-hooks/set-state-in-effect` ESLint errors in `navbar.tsx`, `history/page.tsx`, and `result/[id]/page.tsx` (`npm run lint` passes with **0 errors**).
- Added `inert={isSubmitting}` focus trapping on `/new` form during analysis overlay and `aria-label="Texts ready progress"` on `<Progress>`.
- Completed `DESIGN.md` slop-audit & verified `npm run build` in `frontend/` passes cleanly.

### Next (Phase 7)
- **Phase 7c — README & Verification (Done):**
  - Wrote submission-ready `README.md` with architecture & ER Mermaid diagrams, env var table, copy-paste local setup, design decisions, known limits, and 2-line assumptions note.
  - Verified `backend` `pytest -q` (**25 passed**), `frontend` `npm run lint` (**0 errors**), and `git status -s` (no `.env` or `.env.local` tracked).
- **Remaining manual steps (7a/7b):** Run `002_rpc_create_submission.sql` in Supabase SQL Editor, add `SUPABASE_SERVICE_ROLE_KEY` to Render, push to GitHub, deploy `frontend` to Vercel (`BACKEND_URL=https://distill-h37u.onrender.com`), update Render `FRONTEND_ORIGIN` with the Vercel URL, and test the live E2E flow.

### Account Page Addition (2026-12-05)
- Added SQL migration `backend/migrations/003_add_username.sql` and `PATCH /auth/me` (`UserUpdateIn`, `SupabaseRestClient.update_username`, `test_update_username_flow` — `pytest`: **26 passed**).
- Routed `/account` exclusively through the `Navbar` user dropdown (`Account` + `Sign out`) and mobile sheet, displaying `username || email` on the user button.
- Added username editing form (`id="username-input"`, `id="username-save-btn"`) on `frontend/app/(app)/account/page.tsx` with live navbar sync.
- Verified `npm run lint` (**0 errors**) and `npm run build` (**passed**).
- Added GreenDex-style Gemini fallback models (`GEMINI_FALLBACK_MODELS`), fallback API keys (`GEMINI_API_KEYS`), and per-model rate-limit cooldowns (`GEMINI_RATE_LIMIT_COOLDOWN_SECONDS`) in `backend/app/services/ai_service.py` + `backend/app/core/config.py` + `.env.example` (`pytest -v`: **28 passed**).

### History Actions, Edit/Rerun & AI Titles (2026-12-05)
- Added 5 genre/edge-case sample presets (`General & Civic`, `Contradictory`, `Philosophical`, `Fictional (Spider-Man)`, `Biographical`) to `frontend/lib/sample-texts.ts` + dropdown selector on `/new`.
- Added SQL migration `backend/migrations/004_add_analysis_title.sql` (`analyses.title` + updated `create_submission_with_analysis` RPC) and updated `ai_service.py` `SYSTEM_PROMPT` to generate a concise `TITLE:` alongside the `<=100`-word analysis.
- Added `DELETE /submissions/{id}` (`204`, `404` for non-owned) and `POST /submissions/{id}/rerun` (`201`, bypasses cache) in `backend/app/routers/submissions.py` (`pytest -q`: **30 passed**).
- Added **Edit** (`/new?from={id}`), **Re-run**, **Delete** (with confirmation dialog), and analysis titles to `/history` and `/result/[id]`.

### Rebrand to Distill & Pentagonal Genre Radar (2026-12-05)
- Rebranded frontend, FastAPI (`Distill API`), tests, and `README.md` to **Distill**.
- Added SQL migration `backend/migrations/005_add_analysis_genre.sql` (`analyses.genre` + updated `create_submission_with_analysis` RPC) and updated `ai_service.py` `SYSTEM_PROMPT` to classify each run (`general`, `contradictory`, `philosophical`, `fictional`, `biographical`).
- Added `GET /submissions/stats` (`GenreStatsOut`) and `test_genre_stats_endpoint` (`pytest -q`: **31 passed**).
- Built `frontend/components/genre-radar-chart.tsx` (Stand-stats circular pentagonal radar with `E`–`A` tiers) and wired it into `/account` and `/history` (`npx tsc --noEmit`, `npm run lint`, and `npm run build` all passed).

### Landing Page (2026-12-05)
- Built the Minimalist Ink landing page at `/` (`frontend/app/page.tsx`) with auth-aware navigation (`cookies().get("access_token")`), asymmetrical hero with live 82-word specimen card, 3-step onboarding walkthrough, and 4-item capabilities grid.
- Verified with `npx tsc --noEmit`, `npm run lint`, and `npm run build` (exit code 0; `/` server-rendered on demand).

### Prompt-Injection Grounding (2026-12-05)
- Grounded `SYSTEM_PROMPT` and `GeminiAnalysisService.build_prompt` in `backend/app/services/ai_service.py` using per-request randomized `passage_data_<nonce>` boundaries (stripping any matching nonce from user input), explicit untrusted-data / anti-injection system instructions, and a post-data grounding reminder.
- Added prompt-grounding and injection-payload unit tests in `backend/tests/test_ai_service.py` (`pytest backend/tests -q`: **33 passed**).

### History Side Navbar in `/new` (2026-12-05)
- Added `frontend/components/new-history-sidebar.tsx` (`NewHistorySidebar`) with a collapsible desktop sidebar (`lg+`) and slide-over mobile drawer (`< lg`), displaying recent runs (title, date, genre, word count), direct links to `/result/[id]`, and quick **Edit in workspace** (`/new?from=<id>`) actions.
- Integrated into `frontend/app/(app)/new/page.tsx` with toggle buttons in `#new-sticky-bar` and verified `npx tsc --noEmit`, `npm run lint`, and `npm run build` (exit code 0).

### Account Width, Navbar Alignment & SSE Streaming (2026-12-05)
- Widened `frontend/app/(app)/account/page.tsx` to `max-w-3xl` to match `/history` and aligned **New** / **History** links to the right side of `frontend/components/navbar.tsx`.
- Added `GeminiAnalysisService.stream_analyze` (`backend/app/services/ai_service.py`), `stream_submission_with_analysis` (`backend/app/services/submission_service.py`), and `POST /submissions/stream` (`backend/app/routers/submissions.py`) streaming SSE `chunk`, `done`, and `error` events while preserving atomic single-transaction DB saves and `truncate_to_words(..., 100)`.
- Added `submissionsApi.createStream` (`frontend/lib/api.ts`) and live streaming preview (`#streaming-preview`) inside `#analyzing-overlay` on `/new`.
- Verified with `pytest backend/tests -q` (**35 passed**) and `npx tsc --noEmit`, `npm run lint`, `npm run build` (exit code 0).

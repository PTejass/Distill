# AGENTS.md — Text Analyzer App

Instructions for AI coding agents (Claude Code, Codex, Cursor, etc.).
Full plan: see `docs/IMPLEMENTATION_PLAN_PHASED (1).md` (and `docs/DESIGN.md` for UI tokens/rules). Follow them. Do not change the stack without asking.

> Claude Code reads `CLAUDE.md`. Either copy this file to `CLAUDE.md` or create `CLAUDE.md` containing `@AGENTS.md`.

---

## 1. Project in one paragraph

Logged-in user submits exactly 10 texts (150–250 words each). Backend sends them to Gemini and returns ONE analysis of **≤100 words** (themes, tone, key takeaways). User can view history. Graded on: working E2E flow, code quality, API/Swagger, DB schema, UI/UX, security basics, deployment + README.

## 2. Stack (fixed)

- Frontend: Next.js (App Router), TypeScript, Tailwind, shadcn/ui
- Backend: FastAPI, httpx (Supabase PostgREST + RPC), Pydantic, slowapi
- DB: Supabase Postgres (via PostgREST HTTPS + SQL migrations)
- AI: Gemini Flash (model name from `GEMINI_MODEL` env)
- Auth: Supabase Auth (proxied via FastAPI `/auth/*` into httpOnly cookie)
- Deploy: Vercel (UI), Render (API)

## 3. Hard rules

1. **Never** commit secrets. Env vars only. Keep `.env.example` current.
2. 100-word limit must be enforced **in code** (`word_utils.truncate_to_words`), not only in the prompt.
3. Same word-count definition on frontend and backend: `text.trim().split(/\s+/)`.
4. Every protected route uses the `get_current_user` dependency.
5. Other users' submissions return **404**, never 403.
6. AI failure → nothing saved, return 503/504, UI keeps drafts.
7. Save submission + items + analysis in **one transaction**.
8. All endpoints need response models, status codes, and examples in Swagger.
9. Small conventional commits (`feat(scope): …`, `fix:`, `test:`, `docs:`).
10. Run tests + lint before every commit.
11. **Track progress:** Check off finished items (`[x]` / `☑`) in `docs/IMPLEMENTATION_PLAN_PHASED (1).md` and append a brief entry to `docs/PROGRESS_LOG.md` as each task/phase completes.

---

## 4. Skills to install and use

### 4.1 Superpowers (workflow discipline) — by obra

Install (Claude Code):
```
/plugin marketplace add obra/superpowers-marketplace
/plugin install superpowers@superpowers-marketplace
```
(Also listed in the official marketplace: `/plugin install superpowers@claude-plugins-official`.)
Other agents: `npx skills add obra/superpowers`.

Skills used and when:

| Skill | Use it for |
|---|---|
| `brainstorming` | Before any new feature or screen: refine design first |
| `writing-plans` | Turn a feature into small, ordered tasks |
| `using-git-worktrees` | Isolate each feature on its own branch |
| `executing-plans` / `subagent-driven-development` | Build task by task with checkpoints |
| `test-driven-development` | Backend logic: word utils, AI truncation, auth. Test first |
| `systematic-debugging` | Any failing deploy, CORS, cookie, or DB issue |
| `requesting-code-review` | Before merging each feature |

Workflow per feature: brainstorm → plan → worktree → TDD build → review → merge.

### 4.2 UI UX Pro Max (design intelligence) — by nextlevelbuilder

Install (Claude Code):
```
/plugin marketplace add nextlevelbuilder/ui-ux-pro-max-skill
/plugin install ui-ux-pro-max@ui-ux-pro-max-skill
```
Alternative CLI: `npm install -g ui-ux-pro-max-cli`, then `uipro init --ai claude` inside the project.
Needs Python 3. Restart the session and confirm `ui-ux-pro-max` appears in the skill list.

Use it to **generate and persist the design system once**, then build from it:
```
python3 .claude/skills/ui-ux-pro-max/scripts/search.py \
  "clean modern productivity text analysis tool, light and dark" \
  --design-system --persist -p "Text Analyzer"
```
- Persisted output is the source of truth for colors, type, spacing. If it conflicts with section 6 below, the persisted design system wins; update section 6 to match.
- Domain lookups: `--domain style`, `--domain typography`, `--domain chart`
- Stack guidance: `--stack react` (forms, validation), `--stack html-tailwind` (responsive layout)

### 4.3 Built-in `frontend-design` skill

Use for aesthetic direction and anti-template checks (section 7).

### 4.4 Optional

- `webapp-testing` / Playwright: screenshot each page at 375px, 768px, 1280px and check console errors
- `skill-finder` to look for other relevant skills

---

## 5. UX principles (apply to every screen)

1. **One job per screen.** `/new` = write and submit. `/result` = read analysis. `/history` = browse.
2. **Show state always.** Every async action has loading, success, error. Every list has an empty state.
3. **Validate early, explain clearly.** Inline, next to the field, in plain words ("Add 23 more words to reach 150").
4. **Never lose user work.** Autosave the 10 drafts to `localStorage`; restore on reload and after AI failure.
5. **Prevent errors.** Disable submit until all 10 are valid, and show *why* (tooltip or "4 boxes need attention").
6. **Fast feedback.** Counters update on every keystroke (no debounce above 100ms).
7. **Consistent vocabulary.** Button "Analyze" → toast "Analysis ready". Same verb through the flow.
8. **Errors don't apologize.** Say what happened and the fix: "Analysis timed out. Your texts are saved. Try again."
9. **Empty screen = invitation.** One sentence + one primary action.
10. **Destructive actions confirm.** (e.g., delete history, if added.)

---

## 6. Visual system (default; overridden by ui-ux-pro-max persisted design system)

**Color tokens**
| Token | Light | Dark |
|---|---|---|
| `--bg` | `#F8FAFC` | `#0B1020` |
| `--surface` | `#FFFFFF` | `#131A2E` |
| `--border` | `#E2E8F0` | `#26304A` |
| `--text` | `#0F172A` | `#E6EAF5` |
| `--muted` | `#64748B` | `#94A3B8` |
| `--accent` | `#4F46E5` | `#818CF8` |
| `--success` | `#059669` | `#34D399` |
| `--warning` | `#D97706` | `#FBBF24` |
| `--danger` | `#E11D48` | `#FB7185` |

**Type:** Inter. Scale 12 / 14 / 16 / 20 / 24 / 32. Body 16px, line-height 1.6. Use `tabular-nums` on counters. Line length < 80 characters (analysis text: `max-w-prose`).

**Spacing:** 4px base grid (4, 8, 12, 16, 24, 32, 48).
**Radius:** 8px inputs/buttons, 16px large cards. Different levels, not one radius everywhere.
**Elevation:** borders first, shadow only on floating layers (dialogs, toasts).
**Icons:** one set (Lucide), 16/20px, never emoji as icons.

### Screen specs

**Login / Signup:** single centered card, max-w 400. Email, password (show/hide toggle), primary button full width, inline error, link to the other page.

**`/new` (main screen)**
- Sticky top bar: title, "6/10 ready" + progress bar, **Analyze** button
- Grid of 10 cards: 2 columns ≥1024px, 1 column below
- Each card: label "Text 1" … "Text 10", textarea (min-h 160px, auto-grow), counter chip bottom-right
- Counter states: grey `<150`, green `150–250`, red `>250`. Chip shows number + hint ("123 / 150–250")
- Error text under the box only after blur or submit attempt
- "Fill sample text" secondary button (for reviewers)
- On submit: overlay with spinner + "Analyzing your texts…"; focus moved to overlay; no double submit

**`/result/[id]`:** large card with analysis text, badges (word count, model, date), Copy button, links "New analysis" and "View history".

**`/history`:** list of rows/cards: date, first ~15 words of analysis, word badge. Click → detail. Pagination or "Load more". Skeletons while loading. Empty state with CTA.

**Navbar:** logo/name, links (New, History), user menu with Logout. Collapses to a sheet menu on mobile.

### Motion
- Only motion that answers an action: submit overlay, toast in/out, accordion/expand.
- 150–250ms, ease-out. Respect `prefers-reduced-motion`.
- No scattered entrance animations on every section.

### Copy
- Sentence case, plain verbs, active voice.
- Buttons: "Analyze", "Sign in", "Create account", "Try again", "Copy analysis".
- No filler, no jokes in errors.

---

## 7. Avoid the "AI-generated" look

- No identical rounded cards with the same soft grey shadow everywhere
- No gradient washes as decoration
- No ALL-CAPS tracked-out eyebrow above every heading
- No "01 / 02 / 03" numbering unless it is a real sequence (text boxes 1–10 are one; marketing blocks are not)
- No single word accented in a headline
- No `→` appended to every button
- Spend boldness in **one** place (the analysis result card). Keep the rest quiet.

## 8. Accessibility floor (non-negotiable)

- Contrast ≥ 4.5:1 body text, ≥ 3:1 large text and UI borders
- Visible focus ring on all interactive elements (2px accent, 2px offset)
- Every input has a `<label>` (not placeholder-only)
- Errors linked with `aria-describedby`; counters in `aria-live="polite"` (throttled)
- Loading overlay: `role="status"`; trap focus; announce completion
- Full keyboard path: Tab through 10 boxes → Analyze → result
- Touch targets ≥ 44×44px on mobile
- Respect `prefers-reduced-motion` and `prefers-color-scheme`

## 9. Responsive checks

Test at 375, 768, 1280px. No horizontal scroll. Textareas usable with on-screen keyboard (sticky bar must not cover the active field). Navbar collapses.

---

## 10. Backend conventions

```
backend/app/
  main.py          # app factory, routers, exception handlers
  core/            # config.py (pydantic-settings), security.py, deps.py
  models/          # SQLAlchemy models
  schemas/         # Pydantic in/out
  routers/         # auth.py, submissions.py
  services/        # ai_service.py, word_utils.py
  tests/
```

- Business logic in `services/`, not routers
- AI call: timeout 20s, 1 retry with backoff, catch provider errors → 503/504
- Rate limit `POST /submissions` per user (default 5/hour)
- Hash passwords with argon2/bcrypt; never log tokens, passwords, or full texts
- Cookie: `HttpOnly; Secure; SameSite=Lax`, short expiry

## 11. Frontend conventions

- `lib/api.ts`: single fetch wrapper (credentials included, error normalization)
- `lib/words.ts`: `countWords`, shared rule 150–250
- Server components for pages; client components only for forms and interactivity
- `middleware.ts` redirects unauthenticated users to `/login`
- Forms: controlled inputs, schema validation (zod), show errors on blur/submit
- No `localStorage` for the JWT (cookie only); `localStorage` only for drafts
- Naming & IDs: use short, human-readable, predictable kebab-case `id` / `htmlFor` / `aria-describedby` / `data-testid` attributes (e.g., `text-box-1`, `text-box-1-error`, `word-count-1`, `analyze-submit-btn`) and extract repeated Tailwind utility chains into named components — never auto-generated hash IDs or huge unreadable class strings

## 12. Tests (minimum)

- `word_utils`: count, truncation at sentence boundary, hard cut, exactly 100, empty
- Auth: signup duplicate → 409, wrong password → 401, protected route without cookie → 401
- Submissions: 9 items → 422, 149/251 words → 422, AI failure → 503 and nothing stored, other user's id → 404
- Frontend: counter state logic; Playwright smoke test: login → fill sample → analyze → result → history → logout

## 13. Definition of done (per feature)

- [ ] Tests written first and passing
- [ ] Swagger updated and manually tried
- [ ] Loading, error, empty states present
- [ ] Keyboard + mobile checked
- [ ] No secrets, no console errors
- [ ] Conventional commit pushed

## 14. Pre-delivery checklist

- [ ] Live URL works E2E: signup → login → 10 texts → analysis → history → logout
- [ ] `/docs` lists and runs all APIs
- [ ] ER diagram + Alembic migrations in repo
- [ ] README: setup, env table, architecture, decisions, known limits (cold start)
- [ ] `.env.example` complete, no secrets in git history
- [ ] Render service warmed; Supabase project active
- [ ] 2-line assumptions note ready

# DESIGN.md - Text Analyzer

## Context (from discovery)

- Artifact type: SaaS application (authenticated multi-text workspace, analysis result view, and history browser)
- Positioning: Technical / utilitarian prose tool
- Audience: Logged-in writers, analysts, and engineering reviewers | Primary action: Submit 10 texts (150-250 words each) to generate one <=100-word AI analysis
- Adjectives: Quiet, exact, high-contrast, focused, unhurried
- Visual word translations:
  - Quiet -> monochrome off-white/near-black surfaces with zero decorative gradients or shadows
  - Exact -> monospace `tabular-nums` word counters (`184 / 150-250`) and 1px hairline borders
  - High-contrast -> deep carbon ink (`#0D1117`) on crisp paper (`#F9FAFB`) and off-white (`#EAECEF`) on near-black (`#0B0E14`)
  - Focused -> one job per screen, 65ch reading measure on the analysis result, zero marketing chrome
  - Unhurried -> generous whitespace between sections, tight spacing within field groups, calm 150-200ms ease-out transitions
- Aesthetic essence (3 words): Quiet, sharp, ink-led
- Single-minded proposition: A distraction-free editorial workbench where 10 raw texts distill into one crisp 100-word insight.
- Archetype: Sage (clarity, precision, signal over noise)
- References: admire Linear (keyboard-first clarity, hairline borders), iA Writer (monochrome focus, monospace counters), Anthropic/Claude (calm editorial prose); avoid generic SaaS indigo-gradient dashboards and card-shadow grids.
- Mode: Both (light and dark, respecting `prefers-color-scheme`) | Density: Balanced
- Constraints: Next.js (App Router), Tailwind CSS, shadcn/ui; WCAG 2.2 AA; 375px / 768px / 1280px responsive; `localStorage` draft autosave.

## Aesthetic

- Direction: Minimalist Ink
- Defining trait: 1px hairline borders on flat stepped surfaces with zero drop shadows on resting elements, letting typography and whitespace create hierarchy.
- Signature move: The Hairline Editorial Ledger, pairing crisp `JetBrains Mono` `tabular-nums` word-count meters on the 10-box input grid with a bold `Newsreader` prose spotlight reserved exclusively for the <=100-word analysis result.

## Typography

- Display: `Newsreader` | source: Google Fonts | license: OFL
- Body: `Plus Jakarta Sans` | source: Google Fonts | license: OFL
- Mono: `JetBrains Mono` | source: Google Fonts | license: OFL
- Scale: ratio 1.25 (Major Third), base 16px

| Step | Size | Line-height | Use |
| --- | --- | --- | --- |
| display | 32px (`2rem`) | 1.2 | Analysis spotlight / main heading |
| h1 | 24px (`1.5rem`) | 1.25 | Page title (`/new`, `/history`, `/login`) |
| h2 | 20px (`1.25rem`) | 1.3 | Section / card group heading |
| body | 16px (`1rem`) | 1.6 | Textarea prose, analysis copy, form labels |
| small | 14px (`0.875rem`) | 1.5 | Secondary buttons, helper text, nav links |
| xs | 12px (`0.75rem`) | 1.4 | Monospace word counters, metadata badges |

- Weights: 400 / 500 / 600 (700 reserved for display emphasis) | Measure: 65ch (`max-w-prose`) on analysis output | Tracking notes: `-0.02em` on `display` and `h1`; `0` on body; `tabular-nums` on all numeric counters and dates.

## Color

- Strategy: Monochrome ink-on-paper dominance with a single sharp teal accent (`H ~ 195`) for primary actions, progress, and focus rings, avoiding the default indigo/violet AI-UI band.
- Distribution: 60% neutral background (`bg`) / 30% ink & raised surface (`fg`, `surface`, `border`) / 10% sharp teal accent (`accent`).
- Palette (role -> OKLCH | hex):
  - `bg`: `oklch(0.985 0.002 240)` | `#F9FAFB`
  - `surface`: `oklch(1.00 0 0)` | `#FFFFFF`
  - `fg`: `oklch(0.16 0.008 240)` | `#0D1117`
  - `muted`: `oklch(0.48 0.012 240)` | `#57606A`
  - `border`: `oklch(0.88 0.008 240)` | `#D8DEE4`
  - `accent`: `oklch(0.52 0.12 195)` | `#007B8A`
  - `accent-fg`: `oklch(0.99 0 0)` | `#FFFFFF`
  - `success`: `oklch(0.50 0.13 155)` | `#0E7C52`
  - `warning`: `oklch(0.60 0.14 70)` | `#B45309`
  - `error`: `oklch(0.53 0.18 20)` | `#C81E32`
- Dark mode overrides:
  - `bg`: `oklch(0.15 0.008 240)` | `#0B0E14`
  - `surface`: `oklch(0.19 0.008 240)` | `#131820`
  - `fg`: `oklch(0.94 0.005 240)` | `#EAECEF`
  - `muted`: `oklch(0.68 0.010 240)` | `#94A0B0`
  - `border`: `oklch(0.29 0.010 240)` | `#28303D`
  - `accent`: `oklch(0.72 0.10 195)` | `#4DB8C6`
  - `accent-fg`: `oklch(0.13 0.008 240)` | `#080B10`
  - `success`: `oklch(0.72 0.12 155)` | `#4ADE9F`
  - `warning`: `oklch(0.76 0.13 75)` | `#FBBF24`
  - `error`: `oklch(0.68 0.16 20)` | `#FB7185`

## Spacing, radius, shadow

- Spacing base: `4px` (`0.25rem`), constrained scale: `4, 8, 12, 16, 24, 32, 48, 64px`
- Radius: 2 values only: `6px` (`0.375rem`) for inputs, buttons, and cards; `999px` (`--radius-pill`) for word-count and status chips
- Shadow approach: Defined edge (`1px solid var(--color-border)`), never diffuse shadows on cards or inputs. Floating overlays only (toasts, mobile sheet, analyzing modal) use `0 12px 32px oklch(0.12 0.01 240 / 0.16)`.

## Layout and composition

- Grid: 12-column responsive container (`max-w-6xl` on `/new` 2-column textarea grid >= 1024px, 1-column below; `max-w-3xl` on `/result/[id]` and `/history`; `max-w-sm` centered card on `/login` and `/signup`)
- Spacing rhythm: Tight (`8-12px`) between label, textarea, and counter chip inside each box; generous (`24-32px`) between grid items and major page sections
- Signature layout move: Sticky top command bar on `/new` with live `X/10 ready` hairline progress bar, paired with an asymmetrical editorial result card on `/result/[id]` where `Newsreader` analysis prose leads and metadata sits in a quiet monospace footer
- Density: Balanced | Scanning: F-pattern on `/history` and `/result/[id]`, structured 2-column grid on `/new`
- Responsive: Mobile-first; breakpoints `375px` (single column, sheet nav), `768px` (tablet), `1280px` (2-column `/new` grid). Ensure sticky bar never occludes focused textareas (`scroll-margin-top` on inputs).

## Components and states

- Button hierarchy:
  - Primary filled (`bg-accent text-accent-fg`): "Analyze", "Sign in", "Create account"
  - Secondary outlined (`border border-border bg-surface text-fg`): "Fill sample text", "Copy analysis", "Try again"
  - Tertiary text (`text-muted hover:text-fg`): "View history", "Logout", navigation links
  - States: default, hover (subtle lightness shift), active (`scale(0.99)`), focus (`0 0 0 2px var(--color-bg), 0 0 0 4px var(--color-accent)`), disabled (45% opacity, `cursor-not-allowed`), loading (inline spinner + `aria-busy="true"`).
- Inputs: Explicit `<label>` above every input and textarea (never placeholder-only). Textareas min-height `160px`, auto-grow, inline validation error via `aria-describedby` shown on blur or submit attempt. Word-count chip uses icon/text + color (`<150` muted, `150-250` success, `>250` error) so state is never conveyed by color alone.
- Overlays: Analyzing overlay (`role="status"`, `aria-live="assertive"`, focus trapped on open, restored on close/error). Mobile nav uses slide-over sheet.
- Empty / loading / error:
  - Loading: hairline skeleton blocks matching card geometry
  - Empty (`/history`): single-sentence prompt + primary "Create your first analysis" CTA
  - Error: non-apologetic inline banner with exact cause and "Try again" action; drafts preserved in `localStorage`.
- Focus ring: `box-shadow: 0 0 0 2px var(--color-bg), 0 0 0 4px var(--color-accent)` (no raw browser outline removal without replacement).

## Motion

- Duration scale: `--duration-instant: 100ms`, `--duration-fast: 150ms`, `--duration-normal: 200ms`, `--duration-sheet: 250ms`
- Easing: `--ease-out: cubic-bezier(0.23, 1, 0.32, 1)`, `--ease-exit: cubic-bezier(0.4, 0, 1, 1)`
- What animates: `transform` and `opacity` only (submit overlay fade, toast enter/exit, mobile sheet slide). High-frequency keystroke counters and theme switches are never animated.
- Reduced motion: `@media (prefers-reduced-motion: reduce)` swaps slide/scale transitions for instant or `100ms` opacity fades.

## Iconography

- Set: `lucide-react` | grid: `24px` (rendered `16px` / `20px`) | stroke: `1.5px` | caps/joins: `round` | radius match: yes (matches `6px` UI radius). Never use emojis as icons. Icon-only buttons (password visibility toggle, mobile menu trigger) require `aria-label`.

## Imagery and illustration

- Mode: Minimalist typographic / data-first UI (no stock photography, no hero illustrations, no decorative blobs, no SVG mascots).

## Dark mode

- Base bg: `oklch(0.15 0.008 240)` (`#0B0E14`, near-black, never `#000000`) | fg: `oklch(0.94 0.005 240)` (`#EAECEF`, off-white, never `#FFFFFF`)
- Elevation ramp: `+4 L` step from `bg` (`15`) to `surface` (`19`)
- Accent (dark): `oklch(0.72 0.10 195)` (lighter desaturated teal sibling) | border: `oklch(0.29 0.010 240)` (lighter than surface, zero glow shadows)

## Accessibility

- Contrast: WCAG 2.2 AA verified in both light and dark modes (>= 4.5:1 body, >= 3:1 large text and UI borders)
- Focus: Visible `box-shadow` focus ring on every interactive element; `scroll-margin-top` clears sticky bar
- Keyboard: Full Tab order through nav -> 10 textareas -> Analyze button -> result actions
- Targets: Minimum `44x44px` touch targets on mobile buttons and nav triggers
- Color independence: Word-count chips pair color with numeric range and status text/icon (`123 / 150-250`, `Ready`, `Over limit`)
- Reduced motion: Honored across all overlays and toasts

## Tokens (source of truth)

```css
:root {
  --font-display: "Newsreader", Georgia, serif;
  --font-body: "Plus Jakarta Sans", sans-serif;
  --font-mono: "JetBrains Mono", ui-monospace, monospace;

  --text-xs: 0.75rem;
  --text-sm: 0.875rem;
  --text-base: 1rem;
  --text-lg: 1.25rem;
  --text-xl: 1.5rem;
  --text-2xl: 2rem;

  --space-1: 0.25rem;
  --space-2: 0.5rem;
  --space-3: 0.75rem;
  --space-4: 1rem;
  --space-6: 1.5rem;
  --space-8: 2rem;
  --space-12: 3rem;

  --radius: 0.375rem;
  --radius-pill: 999px;

  --color-bg: oklch(0.985 0.002 240);
  --color-surface: oklch(1 0 0);
  --color-fg: oklch(0.16 0.008 240);
  --color-muted: oklch(0.48 0.012 240);
  --color-border: oklch(0.88 0.008 240);
  --color-accent: oklch(0.52 0.12 195);
  --color-accent-fg: oklch(0.99 0 0);
  --color-success: oklch(0.50 0.13 155);
  --color-warning: oklch(0.60 0.14 70);
  --color-error: oklch(0.53 0.18 20);

  --duration-instant: 100ms;
  --duration-fast: 150ms;
  --duration-normal: 200ms;
  --duration-sheet: 250ms;
  --ease-out: cubic-bezier(0.23, 1, 0.32, 1);
  --ease-exit: cubic-bezier(0.4, 0, 1, 1);
}

.dark,
@media (prefers-color-scheme: dark) {
  :root {
    --color-bg: oklch(0.15 0.008 240);
    --color-surface: oklch(0.19 0.008 240);
    --color-fg: oklch(0.94 0.005 240);
    --color-muted: oklch(0.68 0.010 240);
    --color-border: oklch(0.29 0.010 240);
    --color-accent: oklch(0.72 0.10 195);
    --color-accent-fg: oklch(0.13 0.008 240);
    --color-success: oklch(0.72 0.12 155);
    --color-warning: oklch(0.76 0.13 75);
    --color-error: oklch(0.68 0.16 20);
  }
}
```

- Adapter: Tailwind v4 `@theme` + shadcn/ui semantic variables (`--background`, `--foreground`, `--card`, `--primary`, `--border`, `--radius`).

## Cards and surfaces

- Cards/surfaces: `1px solid var(--color-border)` on `var(--color-surface)`, `var(--radius)` (`6px`), `16px-24px` padding, zero box-shadow | nesting: no cards-in-cards.

## Naming, IDs, and classnames

- **Human-readable, navigable IDs:** All DOM `id`, `htmlFor`, `aria-describedby`, and `data-testid` attributes must be short, predictable, kebab-case names (e.g. `email-input`, `text-box-1` through `text-box-10`, `text-box-1-error`, `word-count-1`, `analyze-submit-btn`, `analysis-result-card`, `history-list`). Never use auto-generated hashes, UUIDs, or long unreadable ID strings.
- **Clean, readable classnames:** Keep Tailwind utility lists concise and grouped; extract repeated multi-utility patterns into named React components (e.g. `TextBoxCard`, `WordCountChip`, `AnalysisCard`) or semantic CSS classes instead of huge inline class strings.

## Skill coordination (`frontend-design-deslop` + `ui-ux-pro-max`)

- **`frontend-design-deslop`** governs aesthetic direction, OKLCH color tokens, typography pairing, anti-slop discipline, and the final `slop-checklist.md` audit.
- **`ui-ux-pro-max`** governs stack-specific Next.js + shadcn/ui implementation patterns:
  - Route groups `(auth)` (no navbar) and `(app)` (with navbar), plus route-level `loading.tsx` and `error.tsx` boundaries.
  - `react-hook-form` + `zodResolver` + shadcn `<Form>` / `<FormMessage>` for accessible form validation.
  - Layout-matched `<Skeleton>` placeholders for `/history` and `/result/[id]` loading states, and native semantic shadcn primitives (`<Button>`, `<Sheet>`, `<Dialog>`).

## Slop audit

- Date: 2026-12-04 | Result: pass (0 tells remaining)
- Notes:
  - Replaced default `Inter` + `#4F46E5` indigo/violet palette with `Newsreader` + `Plus Jakarta Sans` + `JetBrains Mono` and an OKLCH Minimalist Ink + sharp teal (`H 195`) system.
  - Eliminated resting card drop shadows in favor of 1px hairline borders and +4L dark-mode surface elevation.
  - Verified craft-layer specs: full button/input state matrices, `tabular-nums` counters, `prefers-reduced-motion`, WCAG 2.2 AA contrast, and `>=44px` mobile touch targets.

## Changelog

- 2026-12-04: Initial `DESIGN.md` created using `frontend-design-deslop` (Minimalist Ink direction).
- 2026-12-04: Added human-readable naming, ID, and classname conventions.
- 2026-12-04: Added `frontend-design-deslop` + `ui-ux-pro-max` coordination rules (route groups, `loading.tsx`/`error.tsx`, `react-hook-form` + `zodResolver`, `<Skeleton>`).
- 2026-12-05: Phase 6 slop-audit & ESLint/a11y gate passed (`0` lint errors, `inert` overlay focus trap, `aria-label` on progress bar, `shadow-none` hairline cards verified).

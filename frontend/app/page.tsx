import { cookies } from "next/headers";
import Link from "next/link";
import { ArrowRight, Check } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";

const ONBOARDING_STEPS = [
  {
    step: "1",
    title: "Compose or load 10 texts",
    body: "Enter ten passages of 150–250 words each. Live monospace counters track every box, drafts autosave to your browser, and five genre presets let you test immediately.",
  },
  {
    step: "2",
    title: "Distill into ≤100 words",
    body: "Gemini synthesizes all ten texts holistically into a title, a genre classification, and one dense paragraph covering core themes, tone, contradictions, and a concrete takeaway.",
  },
  {
    step: "3",
    title: "Track, edit, and re-run",
    body: "Browse past analyses in History, edit any of the ten boxes to resubmit, re-run fresh syntheses bypassing cache, and watch your five-genre radar rank climb from E to A.",
  },
];

const CAPABILITIES = [
  {
    name: "Hard 100-word guarantee",
    detail:
      "Enforced in three layers: prompt target, token budget, and deterministic sentence-boundary truncation in code.",
  },
  {
    name: "Shared word-count rules",
    detail:
      "Frontend counters and backend validators use the exact same whitespace-split logic so valid drafts never surprise you.",
  },
  {
    name: "Drafts never lost",
    detail:
      "Every keystroke autosaves locally per user and stays intact across page reloads or transient AI timeouts.",
  },
  {
    name: "Content-hash caching",
    detail:
      "Identical 10-text submissions reuse cached analyses instantly, while Re-run lets you force a fresh synthesis anytime.",
  },
];

export default async function LandingPage() {
  const cookieStore = await cookies();
  const isSignedIn = Boolean(cookieStore.get("access_token")?.value);

  return (
    <div id="landing-page" className="flex min-h-screen flex-col bg-background text-foreground">
      <header id="landing-navbar" className="border-b border-border bg-card">
        <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-4 sm:px-6">
          <Link
            href="/"
            className="font-display text-lg font-semibold tracking-tight text-foreground"
          >
            Distill
          </Link>

          <nav aria-label="Landing navigation" className="flex items-center gap-2">
            {isSignedIn ? (
              <>
                <Link
                  id="landing-history-link"
                  href="/history"
                  className={`${buttonVariants({ variant: "ghost", size: "sm" })} min-h-11 sm:min-h-9`}
                >
                  History
                </Link>
                <Link
                  id="landing-workspace-btn"
                  href="/new"
                  className={`${buttonVariants({ variant: "default", size: "sm" })} min-h-11 sm:min-h-9`}
                >
                  Open workspace
                </Link>
              </>
            ) : (
              <>
                <Link
                  id="landing-signin-link"
                  href="/login"
                  className={`${buttonVariants({ variant: "ghost", size: "sm" })} min-h-11 sm:min-h-9`}
                >
                  Sign in
                </Link>
                <Link
                  id="landing-signup-btn"
                  href="/signup"
                  className={`${buttonVariants({ variant: "default", size: "sm" })} min-h-11 sm:min-h-9`}
                >
                  Create account
                </Link>
              </>
            )}
          </nav>
        </div>
      </header>

      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-12 sm:px-6 sm:py-16">
        {/* Hero: asymmetrical split with live output specimen */}
        <section
          id="landing-hero"
          className="grid grid-cols-1 items-start gap-10 border-b border-border pb-14 lg:grid-cols-12"
        >
          <div className="space-y-6 lg:col-span-7">
            <h1 className="font-display text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
              Ten passages in. One crisp 100-word synthesis out.
            </h1>
            <p className="max-w-prose text-base leading-relaxed text-muted-foreground">
              Distill is a focused workspace for synthesizing ten 150–250 word texts into a single,
              high-precision paragraph. Spot overarching themes, tone, and internal contradictions
              without wading through walls of summary.
            </p>

            <div className="flex flex-wrap items-center gap-3 pt-1">
              <Link
                id="hero-primary-cta"
                href={isSignedIn ? "/new" : "/signup"}
                className={`${buttonVariants({ variant: "default" })} min-h-11 gap-2 px-5`}
              >
                <span>{isSignedIn ? "Open workspace" : "Start analyzing"}</span>
                <ArrowRight className="h-4 w-4" strokeWidth={1.5} />
              </Link>
              <Link
                id="hero-secondary-cta"
                href={isSignedIn ? "/history" : "/login"}
                className={`${buttonVariants({ variant: "outline" })} min-h-11 px-5`}
              >
                {isSignedIn ? "View history" : "Sign in"}
              </Link>
            </div>

            <div className="flex flex-wrap items-center gap-x-5 gap-y-2 pt-2 text-xs text-muted-foreground">
              <span className="inline-flex items-center gap-1.5">
                <Check className="h-3.5 w-3.5 text-success" strokeWidth={2} />
                10 boxes · 150–250 words each
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Check className="h-3.5 w-3.5 text-success" strokeWidth={2} />
                Hard-capped ≤100-word output
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Check className="h-3.5 w-3.5 text-success" strokeWidth={2} />
                5 genre presets included
              </span>
            </div>
          </div>

          <aside
            id="hero-specimen-card"
            aria-label="Example Distill output"
            className="rounded-md border border-border bg-card p-5 lg:col-span-5"
          >
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border pb-3">
              <span className="font-display text-base font-semibold text-foreground">
                Enterprise AI Rollout Versus Validation Readiness
              </span>
              <div className="flex items-center gap-1.5">
                <Badge variant="secondary" className="rounded-full font-mono text-xs tabular-nums">
                  82 words
                </Badge>
                <Badge variant="outline" className="rounded-full font-mono text-xs">
                  contradictory
                </Badge>
              </div>
            </div>
            <p className="mt-4 font-display text-base leading-relaxed text-foreground">
              Across the passages, rapid AI adoption is boosting operational speed while straining
              legacy review workflows. The overall tone is pragmatic yet cautious, balancing
              enthusiasm for efficiency gains against mounting compliance concerns. A central
              contradiction emerges between leadership&apos;s push for immediate deployment and
              engineering warnings that validation pipelines remain unready, leaving budget
              allocation unaddressed. Teams should pause broad rollout and pilot automated quality
              checks on one low-risk workflow over the next thirty days before scaling.
            </p>
          </aside>
        </section>

        {/* Onboarding: 3-step sequence */}
        <section id="landing-onboarding" className="border-b border-border py-14">
          <div className="mb-8 max-w-2xl space-y-2">
            <h2 className="font-display text-2xl font-semibold tracking-tight text-foreground">
              How Distill works
            </h2>
            <p className="text-sm text-muted-foreground">
              Three focused steps from raw passages to saved, structured insight.
            </p>
          </div>

          <ol className="grid grid-cols-1 divide-y divide-border rounded-md border border-border bg-card md:grid-cols-3 md:divide-x md:divide-y-0">
            {ONBOARDING_STEPS.map((item) => (
              <li key={item.step} className="space-y-2 p-6">
                <span className="font-mono text-xs font-semibold text-primary">
                  Step {item.step}
                </span>
                <h3 className="font-display text-lg font-medium text-foreground">{item.title}</h3>
                <p className="text-sm leading-relaxed text-muted-foreground">{item.body}</p>
              </li>
            ))}
          </ol>
        </section>

        {/* Capabilities ledger */}
        <section id="landing-features" className="py-14">
          <div className="mb-8 max-w-2xl space-y-2">
            <h2 className="font-display text-2xl font-semibold tracking-tight text-foreground">
              Built for precision and reliability
            </h2>
            <p className="text-sm text-muted-foreground">
              Every constraint is enforced in code and backed by relational storage.
            </p>
          </div>

          <dl className="grid grid-cols-1 gap-6 sm:grid-cols-2">
            {CAPABILITIES.map((cap) => (
              <div
                key={cap.name}
                className="rounded-md border border-border bg-card p-5"
              >
                <dt className="text-sm font-semibold text-foreground">{cap.name}</dt>
                <dd className="mt-1.5 text-sm leading-relaxed text-muted-foreground">
                  {cap.detail}
                </dd>
              </div>
            ))}
          </dl>
        </section>
      </main>

      <footer className="border-t border-border bg-card">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-4 py-6 text-xs text-muted-foreground sm:px-6">
          <span>Distill — 10-passage text synthesis workspace</span>
          <div className="flex items-center gap-4">
            <Link href="/login" className="hover:text-foreground">
              Sign in
            </Link>
            <Link href="/signup" className="hover:text-foreground">
              Create account
            </Link>
            <Link href="/new" className="hover:text-foreground">
              Workspace
            </Link>
            <Link href="/history" className="hover:text-foreground">
              History
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}

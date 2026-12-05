"use client";

import { Suspense, useEffect, useMemo, useRef, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { ChevronDown, History, Loader2, PanelLeftOpen, Sparkles, Trash2 } from "lucide-react";
import { toast } from "sonner";

import { ApiError, authApi, submissionsApi } from "@/lib/api";
import { SAMPLE_PRESETS, SamplePreset } from "@/lib/sample-texts";
import { countWords, getWordStatus, REQUIRED_TEXT_COUNT } from "@/lib/words";
import { NewHistorySidebar } from "@/components/new-history-sidebar";
import { TextBoxCard } from "@/components/text-box-card";
import { Button, buttonVariants } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Progress } from "@/components/ui/progress";

const EMPTY_TEXTS = (): string[] => Array.from({ length: REQUIRED_TEXT_COUNT }, () => "");

function parseStreamPreview(raw: string): { title: string; genre: string; body: string } {
  const lines = raw.split("\n");
  let title = "";
  let genre = "";
  const bodyLines: string[] = [];

  for (const rawLine of lines) {
    const line = rawLine.trim();
    if (!line) continue;
    if (!title && /^title\s*:/i.test(line)) {
      title = line.replace(/^title\s*:\s*/i, "").replace(/[*_`#"']+/g, "").trim();
      continue;
    }
    if (!genre && /^genre\s*:/i.test(line)) {
      genre = line.replace(/^genre\s*:\s*/i, "").trim().toLowerCase();
      continue;
    }
    bodyLines.push(line);
  }

  return { title, genre, body: bodyLines.join(" ") };
}

function NewAnalysisWorkspace() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const fromSubmissionId = searchParams.get("from");
  const [texts, setTexts] = useState<string[]>(EMPTY_TEXTS);
  const [touched, setTouched] = useState<boolean[]>(() =>
    Array.from({ length: REQUIRED_TEXT_COUNT }, () => false)
  );
  const [submitAttempted, setSubmitAttempted] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [streamedRaw, setStreamedRaw] = useState("");
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [boxErrors, setBoxErrors] = useState<Record<number, string>>({});
  const [draftKey, setDraftKey] = useState<string | null>(null);
  const [desktopSidebarOpen, setDesktopSidebarOpen] = useState(true);
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);
  const overlayRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    authApi.health().catch(() => undefined);

    if (fromSubmissionId) {
      submissionsApi
        .get(fromSubmissionId)
        .then((sub) => {
          const loaded = sub.items
            .slice()
            .sort((a, b) => a.position - b.position)
            .map((it) => it.content);
          if (loaded.length === REQUIRED_TEXT_COUNT) {
            setTexts(loaded);
            toast.info("Loaded submission for editing");
          }
        })
        .catch(() => {
          toast.error("Could not load submission to edit");
        });
    }

    authApi
      .me()
      .then((user) => {
        const key = `text-analyzer:drafts:${user.id}`;
        setDraftKey(key);
        if (fromSubmissionId) return;
        try {
          const saved = localStorage.getItem(key);
          if (saved) {
            const parsed = JSON.parse(saved);
            if (Array.isArray(parsed) && parsed.length === REQUIRED_TEXT_COUNT) {
              setTexts(parsed.map((item) => (typeof item === "string" ? item : "")));
            }
          }
        } catch {
          // Ignore malformed localStorage drafts.
        }
      })
      .catch(() => undefined);
  }, [fromSubmissionId]);

  useEffect(() => {
    if (!draftKey) return;
    const timer = window.setTimeout(() => {
      try {
        localStorage.setItem(draftKey, JSON.stringify(texts));
      } catch {
        // Ignore storage quota errors.
      }
    }, 500);
    return () => window.clearTimeout(timer);
  }, [draftKey, texts]);

  useEffect(() => {
    if (isSubmitting) {
      overlayRef.current?.focus();
    }
  }, [isSubmitting]);

  const readyCount = useMemo(
    () => texts.filter((text) => getWordStatus(countWords(text)) === "ready").length,
    [texts]
  );
  const allReady = readyCount === REQUIRED_TEXT_COUNT;
  const remainingCount = REQUIRED_TEXT_COUNT - readyCount;
  const streamPreview = useMemo(() => parseStreamPreview(streamedRaw), [streamedRaw]);

  function handleTextChange(index: number, nextValue: string) {
    setTexts((prev) => {
      const copy = [...prev];
      copy[index] = nextValue;
      return copy;
    });
    if (boxErrors[index]) {
      setBoxErrors((prev) => {
        const copy = { ...prev };
        delete copy[index];
        return copy;
      });
    }
  }

  function handleTextBlur(index: number) {
    setTouched((prev) => {
      if (prev[index]) return prev;
      const copy = [...prev];
      copy[index] = true;
      return copy;
    });
  }

  function handleFillSamples(preset: SamplePreset) {
    setTexts([...preset.texts]);
    setTouched(Array.from({ length: REQUIRED_TEXT_COUNT }, () => false));
    setSubmitAttempted(false);
    setSubmitError(null);
    setBoxErrors({});
    toast.info(`Loaded "${preset.label}" (10 texts)`);
  }

  function handleClear() {
    setTexts(EMPTY_TEXTS());
    setTouched(Array.from({ length: REQUIRED_TEXT_COUNT }, () => false));
    setSubmitAttempted(false);
    setSubmitError(null);
    setBoxErrors({});
    if (draftKey) {
      localStorage.removeItem(draftKey);
    }
    toast.info("Drafts cleared");
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitAttempted(true);
    setSubmitError(null);
    setBoxErrors({});

    if (!allReady || isSubmitting) return;

    setIsSubmitting(true);
    setStreamedRaw("");
    try {
      const result = await submissionsApi.createStream(texts, (delta) => {
        setStreamedRaw((prev) => prev + delta);
      });
      if (draftKey) {
        localStorage.removeItem(draftKey);
      }
      toast.success("Analysis ready");
      router.push(`/result/${result.id}`);
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.status === 401) {
          router.replace("/login");
          return;
        }
        if (err.status === 422) {
          const match = /Text\s+(\d+)/i.exec(err.message);
          if (match) {
            const idx = Number(match[1]) - 1;
            if (idx >= 0 && idx < REQUIRED_TEXT_COUNT) {
              setBoxErrors({ [idx]: err.message });
            }
          }
          setSubmitError(err.message);
        } else if (err.status === 429) {
          setSubmitError("Rate limit reached. Your texts are saved — try again later.");
          toast.error("Too many requests");
        } else if (err.status === 503 || err.status === 504) {
          setSubmitError(
            err.status === 504
              ? "Analysis timed out. Your texts are saved. Try again."
              : "AI service is temporarily unavailable. Your texts are saved. Try again."
          );
          toast.error("Analysis failed");
        } else {
          setSubmitError(err.message);
          toast.error("Submission failed");
        }
      } else {
        setSubmitError("Network error. Your texts are saved. Try again.");
        toast.error("Network error");
      }
      setIsSubmitting(false);
    }
  }

  return (
    <div id="new-workspace-layout" className="flex items-start gap-6">
      <NewHistorySidebar
        activeFromId={fromSubmissionId}
        desktopOpen={desktopSidebarOpen}
        mobileOpen={mobileSidebarOpen}
        onToggleDesktop={() => setDesktopSidebarOpen((prev) => !prev)}
        onCloseMobile={() => setMobileSidebarOpen(false)}
      />

      <section id="new-analysis-workspace" className="min-w-0 flex-1 space-y-6">
        <form onSubmit={handleSubmit} inert={isSubmitting} className="space-y-6">
          <div
            id="new-sticky-bar"
            className="sticky top-0 z-20 -mx-4 border-b border-border bg-background/95 px-4 py-3 backdrop-blur-xs sm:-mx-6 sm:px-6"
          >
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <div className="space-y-1.5">
                <div className="flex items-baseline gap-3">
                  {!desktopSidebarOpen && (
                    <Button
                      id="history-sidebar-open-desktop-btn"
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => setDesktopSidebarOpen(true)}
                      aria-label="Open history sidebar"
                      className="hidden h-8 gap-1.5 px-2.5 text-xs lg:inline-flex"
                    >
                      <PanelLeftOpen className="h-3.5 w-3.5" strokeWidth={1.5} />
                      <span>History</span>
                    </Button>
                  )}
                  <Button
                    id="history-sidebar-open-mobile-btn"
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => setMobileSidebarOpen(true)}
                    aria-label="Open recent analyses"
                    className="inline-flex min-h-11 gap-1.5 px-3 text-xs lg:hidden"
                  >
                    <History className="h-4 w-4" strokeWidth={1.5} />
                    <span>History</span>
                  </Button>
                  <h1 className="font-display text-2xl font-semibold tracking-tight text-foreground">
                    New analysis
                  </h1>
                  <span
                    id="ready-counter"
                    className="font-mono text-xs tabular-nums text-muted-foreground"
                  >
                    {readyCount}/{REQUIRED_TEXT_COUNT} ready
                  </span>
                </div>
              <Progress
                id="ready-progress-bar"
                aria-label="Texts ready progress"
                value={(readyCount / REQUIRED_TEXT_COUNT) * 100}
                className="h-1.5 w-full sm:w-64"
              />
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <DropdownMenu>
                <DropdownMenuTrigger
                  id="fill-sample-btn"
                  disabled={isSubmitting}
                  className={`${buttonVariants({ variant: "outline", size: "sm" })} min-h-11 gap-1.5 sm:min-h-9`}
                >
                  <Sparkles className="h-4 w-4" strokeWidth={1.5} />
                  <span>Fill sample text</span>
                  <ChevronDown className="h-3.5 w-3.5 text-muted-foreground" strokeWidth={1.5} />
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end" className="w-72">
                  <DropdownMenuGroup>
                    <DropdownMenuLabel className="text-xs text-muted-foreground">
                      Choose a 10-text preset
                    </DropdownMenuLabel>
                  </DropdownMenuGroup>
                  <DropdownMenuSeparator />
                  {SAMPLE_PRESETS.map((preset) => (
                    <DropdownMenuItem
                      key={preset.id}
                      id={`sample-preset-${preset.id}`}
                      onClick={() => handleFillSamples(preset)}
                      className="flex cursor-pointer flex-col items-start gap-0.5 py-2"
                    >
                      <span className="text-sm font-medium text-foreground">{preset.label}</span>
                      <span className="text-xs text-muted-foreground">{preset.description}</span>
                    </DropdownMenuItem>
                  ))}
                </DropdownMenuContent>
              </DropdownMenu>

              <Button
                id="clear-drafts-btn"
                type="button"
                variant="ghost"
                size="sm"
                onClick={handleClear}
                disabled={isSubmitting}
                className="min-h-11 sm:min-h-9"
              >
                <Trash2 className="mr-1.5 h-4 w-4" strokeWidth={1.5} />
                Clear
              </Button>

              <Button
                id="analyze-submit-btn"
                type="submit"
                disabled={!allReady || isSubmitting}
                title={
                  allReady
                    ? "Analyze all 10 texts"
                    : `${remainingCount} ${remainingCount === 1 ? "box needs" : "boxes need"} attention`
                }
                className="min-h-11 sm:min-h-9"
              >
                {isSubmitting ? "Analyzing…" : "Analyze"}
              </Button>
            </div>
          </div>

          {!allReady && (
            <p id="submit-helper-text" className="mt-2 text-xs text-muted-foreground">
              {remainingCount} {remainingCount === 1 ? "box needs" : "boxes need"} 150–250 words
              before you can analyze.
            </p>
          )}
        </div>

        {submitError && (
          <div
            id="submit-error-banner"
            role="alert"
            className="rounded-md border border-destructive/40 bg-destructive/10 px-4 py-3 text-sm text-destructive"
          >
            {submitError}
          </div>
        )}

        <div id="text-boxes-grid" className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          {texts.map((text, index) => (
            <TextBoxCard
              key={index}
              index={index}
              value={text}
              showError={submitAttempted || touched[index]}
              serverError={boxErrors[index]}
              onChange={handleTextChange}
              onBlur={handleTextBlur}
            />
          ))}
        </div>
      </form>

      {isSubmitting && (
        <div
          id="analyzing-overlay"
          ref={overlayRef}
          tabIndex={-1}
          role="status"
          aria-live="assertive"
          className="fixed inset-0 z-50 flex items-center justify-center bg-background/80 px-4 backdrop-blur-xs"
        >
          <div className="w-full max-w-lg rounded-md border border-border bg-card p-6 shadow-lg">
            <div className="flex items-center gap-3">
              <Loader2
                className="h-5 w-5 shrink-0 animate-spin text-primary"
                strokeWidth={1.5}
              />
              <div>
                <p className="font-display text-xl font-medium text-foreground">
                  Analyzing your texts…
                </p>
                <p className="text-xs text-muted-foreground">
                  Streaming synthesis (strictly capped at ≤100 words on save).
                </p>
              </div>
            </div>

            {(streamPreview.title || streamPreview.body) && (
              <div
                id="streaming-preview"
                className="mt-4 space-y-2 rounded-md border border-border bg-background/60 p-4 text-left"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  {streamPreview.title && (
                    <p className="font-display text-base font-medium text-foreground">
                      {streamPreview.title}
                    </p>
                  )}
                  <div className="flex items-center gap-2 font-mono text-[11px] tabular-nums text-muted-foreground">
                    {streamPreview.genre && (
                      <span className="rounded border border-border px-1.5 py-0.5 capitalize">
                        {streamPreview.genre}
                      </span>
                    )}
                    {streamPreview.body && (
                      <span>{countWords(streamPreview.body)}w</span>
                    )}
                  </div>
                </div>
                {streamPreview.body && (
                  <p className="text-sm leading-relaxed text-foreground/90">
                    {streamPreview.body}
                    <span className="ml-0.5 inline-block h-3.5 w-1.5 animate-pulse bg-primary align-middle" />
                  </p>
                )}
              </div>
            )}
          </div>
        </div>
      )}
      </section>
    </div>
  );
}

export default function NewAnalysisPage() {
  return (
    <Suspense fallback={<div className="text-sm text-muted-foreground">Loading workspace…</div>}>
      <NewAnalysisWorkspace />
    </Suspense>
  );
}

"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import {
  ArrowLeft,
  ChevronDown,
  ChevronUp,
  Copy,
  Loader2,
  Pencil,
  Plus,
  RotateCw,
} from "lucide-react";
import { toast } from "sonner";

import { ApiError, SubmissionOut, submissionsApi } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Button, buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardFooter, CardHeader } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

export default function ResultDetailPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const submissionId = params.id;

  const [data, setData] = useState<SubmissionOut | null>(null);
  const [loading, setLoading] = useState(true);
  const [notFound, setNotFound] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showTexts, setShowTexts] = useState(false);
  const [rerunning, setRerunning] = useState(false);

  const fetchSubmission = useCallback(async () => {
    try {
      const res = await submissionsApi.get(submissionId);
      setData(res);
      setError(null);
      setNotFound(false);
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.status === 401) {
          router.replace("/login");
          return;
        }
        if (err.status === 404) {
          setNotFound(true);
          return;
        }
        setError(err.message);
      } else {
        setError("Could not load analysis. Try again.");
      }
    } finally {
      setLoading(false);
    }
  }, [submissionId, router]);

  const loadSubmission = useCallback(() => {
    setLoading(true);
    setError(null);
    setNotFound(false);
    void fetchSubmission();
  }, [fetchSubmission]);

  useEffect(() => {
    let cancelled = false;
    submissionsApi
      .get(submissionId)
      .then((res) => {
        if (cancelled) return;
        setData(res);
        setError(null);
        setNotFound(false);
      })
      .catch((err) => {
        if (cancelled) return;
        if (err instanceof ApiError) {
          if (err.status === 401) {
            router.replace("/login");
            return;
          }
          if (err.status === 404) {
            setNotFound(true);
            return;
          }
          setError(err.message);
        } else {
          setError("Could not load analysis. Try again.");
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [submissionId, router]);

  async function handleCopy() {
    if (!data) return;
    try {
      await navigator.clipboard.writeText(data.analysis.analysis_text);
      toast.success("Copied");
    } catch {
      toast.error("Copy failed");
    }
  }

  async function handleRerun() {
    if (!data || rerunning) return;
    setRerunning(true);
    try {
      const created = await submissionsApi.rerun(data.id);
      toast.success("Analysis ready");
      router.push(`/result/${created.id}`);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        router.replace("/login");
        return;
      }
      toast.error(err instanceof ApiError ? err.message : "Re-run failed. Try again.");
      setRerunning(false);
    }
  }

  if (loading) {
    return (
      <div className="mx-auto max-w-3xl space-y-6">
        <Skeleton className="h-8 w-44" />
        <Skeleton className="h-56 w-full" />
      </div>
    );
  }

  if (notFound) {
    return (
      <div
        id="result-not-found"
        className="mx-auto max-w-lg rounded-md border border-border bg-card p-8 text-center"
      >
        <h1 className="font-display text-2xl font-semibold text-foreground">
          Analysis not found
        </h1>
        <p className="mt-2 text-sm text-muted-foreground">
          This submission does not exist or belongs to another account.
        </p>
        <div className="mt-6 flex flex-wrap justify-center gap-3">
          <Link href="/new" className={buttonVariants({ variant: "default" })}>
            New analysis
          </Link>
          <Link href="/history" className={buttonVariants({ variant: "outline" })}>
            View history
          </Link>
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div
        id="result-error"
        role="alert"
        className="mx-auto max-w-lg rounded-md border border-destructive/40 bg-card p-6 text-center"
      >
        <h1 className="font-display text-xl font-semibold text-foreground">
          Could not load analysis
        </h1>
        <p className="mt-2 text-sm text-muted-foreground">{error}</p>
        <Button onClick={loadSubmission} className="mt-4 min-h-11">
          Try again
        </Button>
      </div>
    );
  }

  const formattedDate = new Date(data.created_at).toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });

  return (
    <section id="result-page" className="mx-auto max-w-3xl space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="font-display text-2xl font-semibold tracking-tight text-foreground">
          {data.analysis.title?.trim() || "Analysis"}
        </h1>
        <div className="flex flex-wrap items-center gap-2">
          <Link
            id="result-history-link"
            href="/history"
            className={`${buttonVariants({ variant: "ghost", size: "sm" })} min-h-11 sm:min-h-9`}
          >
            <ArrowLeft className="mr-1.5 h-4 w-4" strokeWidth={1.5} />
            View history
          </Link>
          <Link
            id="result-new-link"
            href="/new"
            className={`${buttonVariants({ variant: "default", size: "sm" })} min-h-11 sm:min-h-9`}
          >
            <Plus className="mr-1.5 h-4 w-4" strokeWidth={1.5} />
            New analysis
          </Link>
        </div>
      </div>

      <Card id="analysis-result-card" className="border border-border bg-card shadow-none">
        <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2 border-b border-border pb-4">
          <div className="flex flex-wrap items-center gap-2">
            <Badge
              id="analysis-word-count-badge"
              variant="secondary"
              className="rounded-full font-mono text-xs tabular-nums"
            >
              {data.analysis.word_count} words
            </Badge>
            <Badge
              id="analysis-model-badge"
              variant="outline"
              className="rounded-full font-mono text-xs"
            >
              {data.analysis.model_used}
            </Badge>
          </div>
          <time
            id="analysis-date"
            dateTime={data.created_at}
            className="font-mono text-xs tabular-nums text-muted-foreground"
          >
            {formattedDate}
          </time>
        </CardHeader>

        <CardContent className="py-6">
          <p
            id="analysis-text-body"
            className="max-w-prose font-display text-lg leading-relaxed text-foreground sm:text-xl"
          >
            {data.analysis.analysis_text}
          </p>
        </CardContent>

        <CardFooter className="flex flex-wrap items-center gap-2 border-t border-border pt-4">
          <Button
            id="copy-analysis-btn"
            variant="outline"
            size="sm"
            onClick={handleCopy}
            className="min-h-11 sm:min-h-9"
          >
            <Copy className="mr-1.5 h-4 w-4" strokeWidth={1.5} />
            Copy analysis
          </Button>
          <Link
            id="result-edit-btn"
            href={`/new?from=${data.id}`}
            className={`${buttonVariants({ variant: "outline", size: "sm" })} min-h-11 sm:min-h-9`}
          >
            <Pencil className="mr-1.5 h-4 w-4" strokeWidth={1.5} />
            Edit &amp; resubmit
          </Link>
          <Button
            id="result-rerun-btn"
            variant="outline"
            size="sm"
            disabled={rerunning}
            onClick={handleRerun}
            className="min-h-11 sm:min-h-9"
          >
            {rerunning ? (
              <Loader2 className="mr-1.5 h-4 w-4 animate-spin" strokeWidth={1.5} />
            ) : (
              <RotateCw className="mr-1.5 h-4 w-4" strokeWidth={1.5} />
            )}
            {rerunning ? "Re-running…" : "Re-run"}
          </Button>
        </CardFooter>
      </Card>

      <div className="space-y-3">
        <Button
          id="submitted-texts-toggle"
          type="button"
          variant="outline"
          aria-expanded={showTexts}
          aria-controls="submitted-texts-list"
          onClick={() => setShowTexts((prev) => !prev)}
          className="min-h-11 w-full justify-between sm:min-h-9"
        >
          <span>Your 10 submitted texts</span>
          {showTexts ? (
            <ChevronUp className="h-4 w-4" strokeWidth={1.5} />
          ) : (
            <ChevronDown className="h-4 w-4" strokeWidth={1.5} />
          )}
        </Button>

        {showTexts && (
          <div id="submitted-texts-list" className="space-y-4">
            {data.items.map((item) => (
              <div
                key={item.position}
                className="rounded-md border border-border bg-card p-4"
              >
                <div className="mb-2 flex items-center justify-between">
                  <span className="text-sm font-medium text-foreground">
                    Text {item.position}
                  </span>
                  <span className="font-mono text-xs tabular-nums text-muted-foreground">
                    {item.word_count} words
                  </span>
                </div>
                <p className="text-sm leading-relaxed text-muted-foreground">{item.content}</p>
              </div>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}

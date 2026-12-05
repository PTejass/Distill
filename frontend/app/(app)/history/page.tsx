"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ChevronLeft, ChevronRight, Plus } from "lucide-react";

import { ApiError, SubmissionSummaryOut, submissionsApi } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Button, buttonVariants } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";

const PAGE_SIZE = 10;

function truncateWordsPreview(text: string, maxWords = 15): string {
  const words = text.trim().split(/\s+/);
  if (words.length <= maxWords) return text;
  return `${words.slice(0, maxWords).join(" ")}…`;
}

export default function HistoryPage() {
  const router = useRouter();
  const [items, setItems] = useState<SubmissionSummaryOut[]>([]);
  const [total, setTotal] = useState(0);
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchHistory = useCallback(
    async (nextOffset: number) => {
      try {
        const res = await submissionsApi.list(PAGE_SIZE, nextOffset);
        setItems(res.items);
        setTotal(res.total);
        setOffset(res.offset);
        setError(null);
      } catch (err) {
        if (err instanceof ApiError && err.status === 401) {
          router.replace("/login");
          return;
        }
        setError(err instanceof ApiError ? err.message : "Could not load history.");
      } finally {
        setLoading(false);
      }
    },
    [router]
  );

  const loadHistory = useCallback(
    (nextOffset: number) => {
      setLoading(true);
      setError(null);
      void fetchHistory(nextOffset);
    },
    [fetchHistory]
  );

  useEffect(() => {
    let cancelled = false;
    submissionsApi
      .list(PAGE_SIZE, 0)
      .then((res) => {
        if (cancelled) return;
        setItems(res.items);
        setTotal(res.total);
        setOffset(res.offset);
        setError(null);
      })
      .catch((err) => {
        if (cancelled) return;
        if (err instanceof ApiError && err.status === 401) {
          router.replace("/login");
          return;
        }
        setError(err instanceof ApiError ? err.message : "Could not load history.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [router]);

  return (
    <section id="history-page" className="mx-auto max-w-3xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="font-display text-2xl font-semibold tracking-tight text-foreground">
          History
        </h1>
        <Link
          id="history-new-link"
          href="/new"
          className={`${buttonVariants({ variant: "default", size: "sm" })} min-h-11 sm:min-h-9`}
        >
          <Plus className="mr-1.5 h-4 w-4" strokeWidth={1.5} />
          New analysis
        </Link>
      </div>

      {loading && (
        <div id="history-skeletons" className="space-y-3">
          {Array.from({ length: 4 }).map((_, idx) => (
            <Skeleton key={idx} className="h-24 w-full" />
          ))}
        </div>
      )}

      {!loading && error && (
        <div
          id="history-error"
          role="alert"
          className="rounded-md border border-destructive/40 bg-card p-6 text-center"
        >
          <p className="text-sm text-destructive">{error}</p>
          <Button onClick={() => loadHistory(offset)} className="mt-4 min-h-11">
            Try again
          </Button>
        </div>
      )}

      {!loading && !error && items.length === 0 && (
        <div
          id="history-empty-state"
          className="rounded-md border border-border bg-card p-10 text-center"
        >
          <p className="text-base text-muted-foreground">
            You have not created any analyses yet.
          </p>
          <Link
            id="empty-create-btn"
            href="/new"
            className={`${buttonVariants({ variant: "default" })} mt-4 min-h-11`}
          >
            Create your first analysis
          </Link>
        </div>
      )}

      {!loading && !error && items.length > 0 && (
        <>
          <div id="history-list" className="space-y-3">
            {items.map((item) => {
              const dateLabel = new Date(item.created_at).toLocaleString(undefined, {
                dateStyle: "medium",
                timeStyle: "short",
              });
              return (
                <Link
                  key={item.id}
                  href={`/result/${item.id}`}
                  className="block rounded-md border border-border bg-card p-4 transition-colors hover:border-primary/60"
                >
                  <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                    <time
                      dateTime={item.created_at}
                      className="font-mono text-xs tabular-nums text-muted-foreground"
                    >
                      {dateLabel}
                    </time>
                    <div className="flex items-center gap-2">
                      <Badge
                        variant="secondary"
                        className="rounded-full font-mono text-xs tabular-nums"
                      >
                        {item.analysis.word_count} words
                      </Badge>
                      <Badge variant="outline" className="rounded-full font-mono text-xs">
                        {item.analysis.model_used}
                      </Badge>
                    </div>
                  </div>
                  <p className="text-sm leading-relaxed text-foreground">
                    {truncateWordsPreview(item.analysis.analysis_text, 15)}
                  </p>
                </Link>
              );
            })}
          </div>

          <div
            id="history-pagination"
            className="flex flex-wrap items-center justify-between gap-3 border-t border-border pt-4"
          >
            <span className="font-mono text-xs tabular-nums text-muted-foreground">
              Showing {offset + 1}–{Math.min(offset + items.length, total)} of {total}
            </span>
            <div className="flex items-center gap-2">
              <Button
                id="history-prev-btn"
                variant="outline"
                size="sm"
                disabled={offset === 0}
                onClick={() => loadHistory(Math.max(0, offset - PAGE_SIZE))}
                className="min-h-11 sm:min-h-9"
              >
                <ChevronLeft className="mr-1 h-4 w-4" strokeWidth={1.5} />
                Previous
              </Button>
              <Button
                id="history-next-btn"
                variant="outline"
                size="sm"
                disabled={offset + items.length >= total}
                onClick={() => loadHistory(offset + PAGE_SIZE)}
                className="min-h-11 sm:min-h-9"
              >
                Next
                <ChevronRight className="ml-1 h-4 w-4" strokeWidth={1.5} />
              </Button>
            </div>
          </div>
        </>
      )}
    </section>
  );
}

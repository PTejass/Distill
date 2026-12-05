"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ChevronLeft,
  ChevronRight,
  Loader2,
  Pencil,
  Plus,
  RotateCw,
  Trash2,
} from "lucide-react";
import { toast } from "sonner";

import { ApiError, GenreStatsOut, SubmissionSummaryOut, submissionsApi } from "@/lib/api";
import { GenreRadarChart } from "@/components/genre-radar-chart";
import { Badge } from "@/components/ui/badge";
import { Button, buttonVariants } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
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
  const [genreStats, setGenreStats] = useState<GenreStatsOut | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [rerunningId, setRerunningId] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<SubmissionSummaryOut | null>(null);
  const [deleting, setDeleting] = useState(false);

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
    Promise.all([submissionsApi.list(PAGE_SIZE, 0), submissionsApi.stats()])
      .then(([res, stats]) => {
        if (cancelled) return;
        setItems(res.items);
        setTotal(res.total);
        setOffset(res.offset);
        setGenreStats(stats);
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

  async function handleRerun(item: SubmissionSummaryOut) {
    if (rerunningId) return;
    setRerunningId(item.id);
    try {
      const created = await submissionsApi.rerun(item.id);
      toast.success("Analysis ready");
      router.push(`/result/${created.id}`);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        router.replace("/login");
        return;
      }
      toast.error(err instanceof ApiError ? err.message : "Re-run failed. Try again.");
      setRerunningId(null);
    }
  }

  async function handleConfirmDelete() {
    if (!deleteTarget || deleting) return;
    setDeleting(true);
    try {
      await submissionsApi.delete(deleteTarget.id);
      const nextItems = items.filter((it) => it.id !== deleteTarget.id);
      const nextTotal = Math.max(0, total - 1);
      setDeleteTarget(null);
      toast.success("Analysis deleted");
      submissionsApi.stats().then(setGenreStats).catch(() => undefined);
      if (nextItems.length === 0 && offset > 0) {
        loadHistory(Math.max(0, offset - PAGE_SIZE));
      } else {
        setItems(nextItems);
        setTotal(nextTotal);
      }
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        router.replace("/login");
        return;
      }
      toast.error(err instanceof ApiError ? err.message : "Could not delete submission.");
    } finally {
      setDeleting(false);
    }
  }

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
            <Skeleton key={idx} className="h-28 w-full" />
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
          {genreStats && (
            <GenreRadarChart counts={genreStats.counts} total={genreStats.total} />
          )}

          <div id="history-list" className="space-y-3">
            {items.map((item) => {
              const dateLabel = new Date(item.created_at).toLocaleString(undefined, {
                dateStyle: "medium",
                timeStyle: "short",
              });
              const title = item.analysis.title?.trim() || "Text Analysis";
              const isRerunning = rerunningId === item.id;

              return (
                <article
                  key={item.id}
                  data-testid={`history-card-${item.id}`}
                  className="rounded-md border border-border bg-card p-4 transition-colors hover:border-primary/50"
                >
                  <Link href={`/result/${item.id}`} className="block space-y-2">
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <h2 className="font-display text-lg font-medium leading-snug text-foreground">
                        {title}
                      </h2>
                      <div className="flex flex-wrap items-center gap-2">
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

                    <p className="text-sm leading-relaxed text-muted-foreground">
                      {truncateWordsPreview(item.analysis.analysis_text, 15)}
                    </p>
                  </Link>

                  <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-border pt-3">
                    <time
                      dateTime={item.created_at}
                      className="font-mono text-xs tabular-nums text-muted-foreground"
                    >
                      {dateLabel}
                    </time>

                    <div className="flex flex-wrap items-center gap-1.5">
                      <Link
                        id={`history-edit-${item.id}`}
                        href={`/new?from=${item.id}`}
                        className={`${buttonVariants({ variant: "ghost", size: "sm" })} min-h-11 sm:min-h-8`}
                      >
                        <Pencil className="mr-1.5 h-3.5 w-3.5" strokeWidth={1.5} />
                        Edit
                      </Link>

                      <Button
                        id={`history-rerun-${item.id}`}
                        type="button"
                        variant="ghost"
                        size="sm"
                        disabled={Boolean(rerunningId)}
                        onClick={() => handleRerun(item)}
                        className="min-h-11 sm:min-h-8"
                      >
                        {isRerunning ? (
                          <Loader2 className="mr-1.5 h-3.5 w-3.5 animate-spin" strokeWidth={1.5} />
                        ) : (
                          <RotateCw className="mr-1.5 h-3.5 w-3.5" strokeWidth={1.5} />
                        )}
                        {isRerunning ? "Re-running…" : "Re-run"}
                      </Button>

                      <Button
                        id={`history-delete-${item.id}`}
                        type="button"
                        variant="ghost"
                        size="sm"
                        disabled={Boolean(rerunningId)}
                        onClick={() => setDeleteTarget(item)}
                        className="min-h-11 text-destructive hover:bg-destructive/10 hover:text-destructive sm:min-h-8"
                      >
                        <Trash2 className="mr-1.5 h-3.5 w-3.5" strokeWidth={1.5} />
                        Delete
                      </Button>
                    </div>
                  </div>
                </article>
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

      <Dialog open={Boolean(deleteTarget)} onOpenChange={(open) => !open && setDeleteTarget(null)}>
        <DialogContent id="delete-confirm-dialog">
          <DialogHeader>
            <DialogTitle className="font-display">Delete submission?</DialogTitle>
            <DialogDescription>
              This permanently removes{" "}
              <span className="font-medium text-foreground">
                {deleteTarget?.analysis.title?.trim() || "this analysis"}
              </span>{" "}
              and all 10 submitted texts. This action cannot be undone.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button
              id="delete-cancel-btn"
              type="button"
              variant="outline"
              disabled={deleting}
              onClick={() => setDeleteTarget(null)}
              className="min-h-11 sm:min-h-9"
            >
              Cancel
            </Button>
            <Button
              id="delete-confirm-btn"
              type="button"
              variant="destructive"
              disabled={deleting}
              onClick={handleConfirmDelete}
              className="min-h-11 sm:min-h-9"
            >
              {deleting ? (
                <>
                  <Loader2 className="mr-1.5 h-4 w-4 animate-spin" strokeWidth={1.5} />
                  Deleting…
                </>
              ) : (
                "Delete"
              )}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </section>
  );
}

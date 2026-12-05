"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowUpRight,
  History,
  PanelLeftClose,
  Pencil,
  RotateCw,
  X,
} from "lucide-react";

import { SubmissionSummaryOut, submissionsApi } from "@/lib/api";
import { Button } from "@/components/ui/button";

interface NewHistorySidebarProps {
  activeFromId: string | null;
  desktopOpen: boolean;
  mobileOpen: boolean;
  onToggleDesktop: () => void;
  onCloseMobile: () => void;
}

function formatShortDate(iso: string): string {
  try {
    return new Intl.DateTimeFormat("en-US", {
      month: "short",
      day: "numeric",
    }).format(new Date(iso));
  } catch {
    return "";
  }
}

export function NewHistorySidebar({
  activeFromId,
  desktopOpen,
  mobileOpen,
  onToggleDesktop,
  onCloseMobile,
}: NewHistorySidebarProps) {
  const [items, setItems] = useState<SubmissionSummaryOut[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  function handleRetry() {
    setLoading(true);
    setError(null);
    submissionsApi
      .list(12, 0)
      .then((res) => {
        setItems(res.items);
        setTotal(res.total);
      })
      .catch(() => {
        setError("Could not load recent runs.");
      })
      .finally(() => {
        setLoading(false);
      });
  }

  useEffect(() => {
    let active = true;
    submissionsApi
      .list(12, 0)
      .then((res) => {
        if (!active) return;
        setItems(res.items);
        setTotal(res.total);
      })
      .catch(() => {
        if (!active) return;
        setError("Could not load recent runs.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!mobileOpen) return;
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        onCloseMobile();
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [mobileOpen, onCloseMobile]);

  const listContent = (
    <div className="flex h-full flex-col">
      <div className="flex items-center justify-between border-b border-border px-3.5 py-3">
        <div className="flex items-center gap-2">
          <History className="h-4 w-4 text-muted-foreground" strokeWidth={1.5} />
          <span className="font-mono text-xs font-medium uppercase tracking-wider text-muted-foreground">
            Recent runs
          </span>
          {total > 0 && (
            <span className="font-mono text-[11px] tabular-nums text-muted-foreground">
              ({total})
            </span>
          )}
        </div>

        <button
          type="button"
          onClick={mobileOpen ? onCloseMobile : onToggleDesktop}
          aria-label={mobileOpen ? "Close history sidebar" : "Collapse history sidebar"}
          className="inline-flex min-h-9 min-w-9 items-center justify-center rounded-md text-muted-foreground transition-colors hover:bg-muted/60 hover:text-foreground focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
        >
          {mobileOpen ? (
            <X className="h-4 w-4" strokeWidth={1.5} />
          ) : (
            <PanelLeftClose className="h-4 w-4" strokeWidth={1.5} />
          )}
        </button>
      </div>

      <div className="flex-1 overflow-y-auto px-2 py-2.5">
        {loading && (
          <div id="history-sidebar-loading" className="space-y-2 px-1.5">
            {Array.from({ length: 4 }).map((_, idx) => (
              <div
                key={idx}
                className="space-y-1.5 rounded-md border border-border/60 bg-background/60 p-2.5"
              >
                <div className="h-3.5 w-4/5 animate-pulse rounded bg-muted" />
                <div className="h-3 w-2/5 animate-pulse rounded bg-muted" />
              </div>
            ))}
          </div>
        )}

        {!loading && error && (
          <div className="space-y-2 rounded-md border border-border p-3 text-xs text-muted-foreground">
            <p>{error}</p>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={handleRetry}
              className="h-8 gap-1.5 text-xs"
            >
              <RotateCw className="h-3.5 w-3.5" strokeWidth={1.5} />
              Retry
            </Button>
          </div>
        )}

        {!loading && !error && items.length === 0 && (
          <div id="history-sidebar-empty" className="px-2 py-6 text-center">
            <p className="text-xs text-muted-foreground">
              No past runs yet. Your completed analyses will appear here.
            </p>
          </div>
        )}

        {!loading && !error && items.length > 0 && (
          <ul className="space-y-1" aria-label="Recent submissions">
            {items.map((item) => {
              const isEditing = activeFromId === item.id;
              const title = item.analysis.title?.trim() || "Untitled analysis";
              const genre = item.analysis.genre?.trim() || "general";
              const dateLabel = formatShortDate(item.created_at);

              return (
                <li
                  key={item.id}
                  id={`history-sidebar-item-${item.id}`}
                  className={`group rounded-md border transition-colors ${
                    isEditing
                      ? "border-primary/50 bg-primary/5"
                      : "border-transparent hover:border-border hover:bg-muted/40"
                  }`}
                >
                  <div className="flex items-start justify-between gap-1.5 p-2">
                    <Link
                      href={`/result/${item.id}`}
                      onClick={onCloseMobile}
                      className="min-w-0 flex-1 rounded-sm focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
                    >
                      <p className="line-clamp-2 text-sm font-medium leading-snug text-foreground">
                        {title}
                      </p>
                      <div className="mt-1 flex items-center gap-1.5 font-mono text-[11px] tabular-nums text-muted-foreground">
                        <span>{dateLabel}</span>
                        <span aria-hidden="true">·</span>
                        <span className="capitalize">{genre}</span>
                        <span aria-hidden="true">·</span>
                        <span>{item.analysis.word_count}w</span>
                      </div>
                    </Link>

                    <Link
                      id={`history-sidebar-edit-${item.id}`}
                      href={`/new?from=${item.id}`}
                      onClick={onCloseMobile}
                      title="Load texts into workspace"
                      aria-label={`Edit ${title} in workspace`}
                      className="mt-0.5 inline-flex h-8 w-8 shrink-0 items-center justify-center rounded text-muted-foreground opacity-80 transition-colors hover:bg-background hover:text-foreground group-hover:opacity-100 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
                    >
                      <Pencil className="h-3.5 w-3.5" strokeWidth={1.5} />
                    </Link>
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </div>

      <div className="border-t border-border px-3.5 py-2.5">
        <Link
          id="history-sidebar-all-link"
          href="/history"
          onClick={onCloseMobile}
          className="inline-flex min-h-9 w-full items-center justify-between rounded-md px-2 text-xs font-medium text-muted-foreground transition-colors hover:bg-muted/50 hover:text-foreground focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
        >
          <span>View all history</span>
          <ArrowUpRight className="h-3.5 w-3.5" strokeWidth={1.5} />
        </Link>
      </div>
    </div>
  );

  return (
    <>
      {desktopOpen && (
        <aside
          id="history-sidebar"
          aria-label="Recent analyses"
          className="hidden lg:block lg:w-64 lg:shrink-0"
        >
          <div className="sticky top-4 max-h-[calc(100vh-5rem)] overflow-hidden rounded-lg border border-border bg-card">
            {listContent}
          </div>
        </aside>
      )}

      {mobileOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden" role="dialog" aria-modal="true" aria-label="Recent analyses">
          <div
            className="fixed inset-0 bg-background/75 backdrop-blur-xs"
            onClick={onCloseMobile}
          />
          <aside
            id="history-sidebar-mobile"
            className="relative z-10 flex h-full w-72 max-w-[85vw] flex-col border-r border-border bg-card shadow-lg"
          >
            {listContent}
          </aside>
        </div>
      )}
    </>
  );
}

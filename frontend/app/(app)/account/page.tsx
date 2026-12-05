"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { LogOut, Moon, Plus, Sun, Trash2 } from "lucide-react";
import { toast } from "sonner";

import { ApiError, authApi, submissionsApi, UserProfile } from "@/lib/api";
import { Button, buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

export default function AccountPage() {
  const router = useRouter();
  const [user, setUser] = useState<UserProfile | null>(null);
  const [totalAnalyses, setTotalAnalyses] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isDark, setIsDark] = useState(false);

  useEffect(() => {
    let cancelled = false;
    queueMicrotask(() => {
      if (!cancelled) {
        setIsDark(document.documentElement.classList.contains("dark"));
      }
    });

    Promise.all([authApi.me(), submissionsApi.list(1, 0)])
      .then(([profile, list]) => {
        if (cancelled) return;
        setUser(profile);
        setTotalAnalyses(list.total);
        setError(null);
      })
      .catch((err) => {
        if (cancelled) return;
        if (err instanceof ApiError && err.status === 401) {
          router.replace("/login");
          return;
        }
        setError(err instanceof ApiError ? err.message : "Could not load account details.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [router]);

  function handleRetry() {
    setLoading(true);
    setError(null);
    Promise.all([authApi.me(), submissionsApi.list(1, 0)])
      .then(([profile, list]) => {
        setUser(profile);
        setTotalAnalyses(list.total);
      })
      .catch((err) => {
        if (err instanceof ApiError && err.status === 401) {
          router.replace("/login");
          return;
        }
        setError(err instanceof ApiError ? err.message : "Could not load account details.");
      })
      .finally(() => setLoading(false));
  }

  function handleThemeSet(mode: "light" | "dark") {
    const root = document.documentElement;
    root.classList.remove("light", "dark");
    root.classList.add(mode);
    localStorage.setItem("theme", mode);
    setIsDark(mode === "dark");
  }

  function handleClearSavedDrafts() {
    if (!user) return;
    localStorage.removeItem(`text-analyzer:drafts:${user.id}`);
    toast.success("Saved drafts cleared");
  }

  async function handleLogout() {
    try {
      await authApi.logout();
    } catch {
      // Redirect even if remote revocation fails.
    }
    toast.success("Signed out");
    router.push("/login");
    router.refresh();
  }

  if (loading) {
    return (
      <div className="mx-auto max-w-2xl space-y-6">
        <Skeleton className="h-8 w-40" />
        <Skeleton className="h-44 w-full" />
        <Skeleton className="h-36 w-full" />
      </div>
    );
  }

  if (error || !user) {
    return (
      <div
        id="account-error"
        role="alert"
        className="mx-auto max-w-lg rounded-md border border-destructive/40 bg-card p-6 text-center"
      >
        <p className="text-sm text-destructive">{error || "Unable to load account."}</p>
        <Button onClick={handleRetry} className="mt-4 min-h-11">
          Try again
        </Button>
      </div>
    );
  }

  const memberSince = new Date(user.created_at).toLocaleDateString(undefined, {
    dateStyle: "medium",
  });

  return (
    <section id="account-page" className="mx-auto max-w-2xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="font-display text-2xl font-semibold tracking-tight text-foreground">
          Account
        </h1>
        <Link
          id="account-new-link"
          href="/new"
          className={`${buttonVariants({ variant: "default", size: "sm" })} min-h-11 sm:min-h-9`}
        >
          <Plus className="mr-1.5 h-4 w-4" strokeWidth={1.5} />
          New analysis
        </Link>
      </div>

      <Card id="account-profile-card" className="border border-border bg-card shadow-none">
        <CardHeader className="border-b border-border pb-4">
          <CardTitle className="font-display text-xl">Profile</CardTitle>
          <CardDescription>Your authenticated Text Analyzer account.</CardDescription>
        </CardHeader>
        <CardContent className="divide-y divide-border pt-2">
          <div className="flex flex-wrap items-center justify-between gap-2 py-3">
            <span className="text-sm text-muted-foreground">Email</span>
            <span id="account-email" className="text-sm font-medium text-foreground">
              {user.email}
            </span>
          </div>
          <div className="flex flex-wrap items-center justify-between gap-2 py-3">
            <span className="text-sm text-muted-foreground">Member since</span>
            <span
              id="account-created-at"
              className="font-mono text-xs tabular-nums text-foreground"
            >
              {memberSince}
            </span>
          </div>
          <div className="flex flex-wrap items-center justify-between gap-2 py-3">
            <span className="text-sm text-muted-foreground">Saved analyses</span>
            <span
              id="account-total-analyses"
              className="font-mono text-xs tabular-nums text-foreground"
            >
              {totalAnalyses ?? 0}
            </span>
          </div>
          <div className="flex flex-wrap items-center justify-between gap-2 py-3">
            <span className="text-sm text-muted-foreground">User ID</span>
            <span
              id="account-user-id"
              className="font-mono text-xs text-muted-foreground"
            >
              {user.id}
            </span>
          </div>
        </CardContent>
      </Card>

      <Card id="account-session-card" className="border border-border bg-card shadow-none">
        <CardHeader className="border-b border-border pb-4">
          <CardTitle className="font-display text-xl">Preferences & session</CardTitle>
          <CardDescription>Manage appearance, local drafts, and sign out.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4 pt-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-sm font-medium text-foreground">Appearance</p>
              <p className="text-xs text-muted-foreground">Switch between light and dark ink.</p>
            </div>
            <div className="flex items-center gap-2">
              <Button
                id="account-theme-light-btn"
                type="button"
                variant={isDark ? "outline" : "default"}
                size="sm"
                onClick={() => handleThemeSet("light")}
                className="min-h-11 sm:min-h-9"
              >
                <Sun className="mr-1.5 h-4 w-4" strokeWidth={1.5} />
                Light
              </Button>
              <Button
                id="account-theme-dark-btn"
                type="button"
                variant={isDark ? "default" : "outline"}
                size="sm"
                onClick={() => handleThemeSet("dark")}
                className="min-h-11 sm:min-h-9"
              >
                <Moon className="mr-1.5 h-4 w-4" strokeWidth={1.5} />
                Dark
              </Button>
            </div>
          </div>

          <div className="border-t border-border pt-4 flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-sm font-medium text-foreground">Local drafts</p>
              <p className="text-xs text-muted-foreground">
                Remove autosaved texts stored in this browser.
              </p>
            </div>
            <Button
              id="account-clear-drafts-btn"
              type="button"
              variant="outline"
              size="sm"
              onClick={handleClearSavedDrafts}
              className="min-h-11 sm:min-h-9"
            >
              <Trash2 className="mr-1.5 h-4 w-4" strokeWidth={1.5} />
              Clear drafts
            </Button>
          </div>

          <div className="border-t border-border pt-4 flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-sm font-medium text-foreground">Session</p>
              <p className="text-xs text-muted-foreground">
                Sign out and clear your session cookie.
              </p>
            </div>
            <Button
              id="account-logout-btn"
              type="button"
              variant="outline"
              size="sm"
              onClick={handleLogout}
              className="min-h-11 sm:min-h-9"
            >
              <LogOut className="mr-1.5 h-4 w-4" strokeWidth={1.5} />
              Sign out
            </Button>
          </div>
        </CardContent>
      </Card>
    </section>
  );
}

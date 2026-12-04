"use client";

import { Button } from "@/components/ui/button";

export default function AppError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div
      role="alert"
      className="mx-auto max-w-lg rounded-md border border-destructive/40 bg-card p-6 text-center"
    >
      <h1 className="font-display text-xl font-semibold text-foreground">
        Something went wrong
      </h1>
      <p className="mt-2 text-sm text-muted-foreground">
        {error.message || "We could not load this page."}
      </p>
      <Button onClick={reset} className="mt-4 min-h-11">
        Try again
      </Button>
    </div>
  );
}

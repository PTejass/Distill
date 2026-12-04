"use client";

import { useEffect, useRef } from "react";
import { AlertCircle, Check } from "lucide-react";

import { countWords, getWordStatus, MAX_WORDS, MIN_WORDS } from "@/lib/words";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";

interface TextBoxCardProps {
  index: number;
  value: string;
  showError: boolean;
  serverError?: string;
  onChange: (index: number, nextValue: string) => void;
  onBlur: (index: number) => void;
}

export function TextBoxCard({
  index,
  value,
  showError,
  serverError,
  onChange,
  onBlur,
}: TextBoxCardProps) {
  const num = index + 1;
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);
  const words = countWords(value);
  const status = getWordStatus(words);

  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.max(160, el.scrollHeight)}px`;
  }, [value]);

  let inlineMessage: string | null = serverError ?? null;
  if (!inlineMessage && showError && status !== "ready") {
    if (words < MIN_WORDS) {
      const diff = MIN_WORDS - words;
      inlineMessage = `Add ${diff} more ${diff === 1 ? "word" : "words"} to reach ${MIN_WORDS}.`;
    } else {
      const diff = words - MAX_WORDS;
      inlineMessage = `Remove ${diff} ${diff === 1 ? "word" : "words"} to stay under ${MAX_WORDS}.`;
    }
  }

  const chipTone =
    status === "ready"
      ? "border-success/30 bg-success/10 text-success"
      : status === "over"
        ? "border-destructive/40 bg-destructive/10 text-destructive"
        : "border-border bg-secondary text-muted-foreground";

  const hasError = Boolean(inlineMessage);

  return (
    <div
      data-testid={`text-box-card-${num}`}
      className="flex flex-col rounded-md border border-border bg-card p-4"
    >
      <div className="mb-2 flex items-center justify-between gap-2">
        <Label htmlFor={`text-box-${num}`} className="text-sm font-medium text-foreground">
          Text {num}
        </Label>
        <span
          id={`word-count-${num}`}
          aria-live="polite"
          className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 font-mono text-xs tabular-nums ${chipTone}`}
        >
          {status === "ready" && <Check className="h-3 w-3" strokeWidth={2} />}
          {status === "over" && <AlertCircle className="h-3 w-3" strokeWidth={2} />}
          <span>
            {words} / {MIN_WORDS}–{MAX_WORDS}
          </span>
          {status === "ready" && <span>· Ready</span>}
        </span>
      </div>

      <Textarea
        ref={textareaRef}
        id={`text-box-${num}`}
        value={value}
        onChange={(e) => onChange(index, e.target.value)}
        onBlur={() => onBlur(index)}
        placeholder={`Paste or write 150–250 words for Text ${num}…`}
        aria-invalid={hasError}
        aria-describedby={hasError ? `text-box-${num}-error` : undefined}
        className="min-h-[160px] resize-none scroll-mt-28 border-border bg-background text-base leading-relaxed"
      />

      {inlineMessage && (
        <p id={`text-box-${num}-error`} className="mt-2 text-sm text-destructive">
          {inlineMessage}
        </p>
      )}
    </div>
  );
}

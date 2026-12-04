export const REQUIRED_TEXT_COUNT = 10;
export const MIN_WORDS = 150;
export const MAX_WORDS = 250;

export type WordCountStatus = "short" | "ready" | "over";

/** Count whitespace-separated words (matches backend word_utils.count_words). */
export function countWords(text: string): number {
  const trimmed = text.trim();
  if (!trimmed) return 0;
  return trimmed.split(/\s+/).length;
}

export function getWordStatus(count: number): WordCountStatus {
  if (count < MIN_WORDS) return "short";
  if (count > MAX_WORDS) return "over";
  return "ready";
}

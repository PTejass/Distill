import re

_SENT_END = re.compile(r'[.!?]["\')\]]*$')


def count_words(text: str) -> int:
    """Count whitespace-separated words in text."""
    return len(text.split())


def truncate_to_words(text: str, limit: int = 100) -> str:
    """Enforce a hard word-count cap, preferring a clean sentence boundary."""
    words = text.split()
    if len(words) <= limit:
        return " ".join(words)

    head = words[:limit]
    min_sentence_words = limit // 2
    for idx in range(len(head) - 1, -1, -1):
        if _SENT_END.search(head[idx]) and (idx + 1) >= min_sentence_words:
            return " ".join(head[: idx + 1])

    return " ".join(head)

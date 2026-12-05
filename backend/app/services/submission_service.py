import hashlib
import json
from uuid import UUID

from app.schemas.auth import UserOut
from app.schemas.submission import (
    GenreStatsOut,
    SubmissionListOut,
    SubmissionOut,
    SubmissionSummaryOut,
)
from app.services.ai_service import GeminiAnalysisService
from app.services.supabase_rest import SupabaseRestClient
from app.services.word_utils import count_words


def normalize_texts(texts: list[str]) -> list[str]:
    """Normalize whitespace in each text for consistent hashing and AI input."""
    return [" ".join(text.split()) for text in texts]


def compute_content_hash(normalized_texts: list[str]) -> str:
    """Compute SHA-256 hash of the ordered normalized 10 texts."""
    serialized = json.dumps(normalized_texts, ensure_ascii=False)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


async def create_submission_with_analysis(
    rest: SupabaseRestClient,
    user: UserOut,
    raw_texts: list[str],
    ai_service: GeminiAnalysisService,
    *,
    use_cache: bool = True,
) -> SubmissionOut:
    """Analyze 10 texts (or reuse cached analysis) and persist atomically via RPC."""
    normalized = normalize_texts(raw_texts)
    content_hash = compute_content_hash(normalized)

    cached = await rest.find_cached_analysis(content_hash) if use_cache else None
    if cached is not None:
        title = cached.get("title")
        genre = str(cached.get("genre") or "general")
        analysis_text = str(cached["analysis_text"])
        model_used = str(cached["model_used"])
    else:
        title, genre, analysis_text, model_used = await ai_service.analyze(normalized)

    analysis_word_count = count_words(analysis_text)
    items_payload = [
        {
            "position": idx,
            "content": raw_text.strip(),
            "word_count": count_words(raw_text),
        }
        for idx, raw_text in enumerate(raw_texts, start=1)
    ]

    created = await rest.create_submission_rpc(
        user_id=user.id,
        content_hash=content_hash,
        items=items_payload,
        title=title,
        genre=genre,
        analysis_text=analysis_text,
        word_count=analysis_word_count,
        model_used=model_used,
    )
    return SubmissionOut.model_validate(created)


async def list_user_submissions(
    rest: SupabaseRestClient,
    user_id: UUID,
    *,
    limit: int = 10,
    offset: int = 0,
) -> SubmissionListOut:
    """Return paginated submissions (newest first) and total count for user_id."""
    rows, total = await rest.list_submissions(user_id, limit=limit, offset=offset)
    return SubmissionListOut(
        items=[SubmissionSummaryOut.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


async def get_user_submission(
    rest: SupabaseRestClient,
    user_id: UUID,
    submission_id: UUID,
) -> SubmissionOut | None:
    """Return a user's submission with ordered items and analysis, or None."""
    row = await rest.get_submission(user_id, submission_id)
    if row is None:
        return None
    return SubmissionOut.model_validate(row)


async def delete_user_submission(
    rest: SupabaseRestClient,
    user_id: UUID,
    submission_id: UUID,
) -> bool:
    """Delete a user-owned submission, returning True if deleted."""
    return await rest.delete_submission(user_id, submission_id)


async def rerun_user_submission(
    rest: SupabaseRestClient,
    user: UserOut,
    submission_id: UUID,
    ai_service: GeminiAnalysisService,
) -> SubmissionOut | None:
    """Re-run Gemini analysis on an existing submission's 10 texts (bypassing cache)."""
    existing = await get_user_submission(rest, user.id, submission_id)
    if existing is None:
        return None
    raw_texts = [item.content for item in existing.items]
    return await create_submission_with_analysis(
        rest=rest,
        user=user,
        raw_texts=raw_texts,
        ai_service=ai_service,
        use_cache=False,
    )


async def get_user_genre_stats(rest: SupabaseRestClient, user_id: UUID) -> GenreStatsOut:
    """Return per-genre submission counts and total for user_id."""
    counts = await rest.get_genre_stats(user_id)
    return GenreStatsOut(counts=counts, total=sum(counts.values()))

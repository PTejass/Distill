import hashlib
import json
from uuid import UUID

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, joinedload

from app.models import Analysis, Submission, SubmissionItem, User
from app.services.ai_service import GeminiAnalysisService
from app.services.word_utils import count_words


def normalize_texts(texts: list[str]) -> list[str]:
    """Normalize whitespace in each text for consistent hashing and AI input."""
    return [" ".join(text.split()) for text in texts]


def compute_content_hash(normalized_texts: list[str]) -> str:
    """Compute SHA-256 hash of the ordered normalized 10 texts."""
    serialized = json.dumps(normalized_texts, ensure_ascii=False)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def find_cached_analysis(db: Session, content_hash: str) -> Analysis | None:
    """Return the most recent cached analysis matching content_hash, if any."""
    stmt = (
        select(Analysis)
        .join(Submission, Analysis.submission_id == Submission.id)
        .where(Submission.content_hash == content_hash)
        .order_by(desc(Analysis.created_at))
        .limit(1)
    )
    return db.execute(stmt).scalar_one_or_none()


async def create_submission_with_analysis(
    db: Session,
    user: User,
    raw_texts: list[str],
    ai_service: GeminiAnalysisService,
) -> Submission:
    """Analyze 10 texts (or reuse cached analysis) and persist in a single transaction."""
    normalized = normalize_texts(raw_texts)
    content_hash = compute_content_hash(normalized)

    cached = find_cached_analysis(db, content_hash)
    if cached is not None:
        analysis_text = cached.analysis_text
        model_used = cached.model_used
    else:
        analysis_text, model_used = await ai_service.analyze(normalized)

    analysis_word_count = count_words(analysis_text)

    submission = Submission(user_id=user.id, content_hash=content_hash)
    db.add(submission)
    db.flush()

    items = [
        SubmissionItem(
            submission_id=submission.id,
            position=idx,
            content=raw_text.strip(),
            word_count=count_words(raw_text),
        )
        for idx, raw_text in enumerate(raw_texts, start=1)
    ]
    db.add_all(items)

    analysis = Analysis(
        submission_id=submission.id,
        analysis_text=analysis_text,
        word_count=analysis_word_count,
        model_used=model_used,
    )
    db.add(analysis)

    db.commit()
    db.refresh(submission)
    return submission


def list_user_submissions(
    db: Session,
    user_id: UUID,
    *,
    limit: int = 10,
    offset: int = 0,
) -> tuple[list[Submission], int]:
    """Return paginated submissions (newest first) and total count for user_id."""
    total_stmt = select(func.count(Submission.id)).where(Submission.user_id == user_id)
    total = int(db.execute(total_stmt).scalar_one())

    stmt = (
        select(Submission)
        .options(joinedload(Submission.analysis))
        .where(Submission.user_id == user_id)
        .order_by(desc(Submission.created_at))
        .offset(offset)
        .limit(limit)
    )
    rows = list(db.execute(stmt).scalars().all())
    return rows, total


def get_user_submission(
    db: Session,
    user_id: UUID,
    submission_id: UUID,
) -> Submission | None:
    """Return a user's submission with ordered items and analysis, or None."""
    stmt = (
        select(Submission)
        .options(joinedload(Submission.items), joinedload(Submission.analysis))
        .where(Submission.id == submission_id, Submission.user_id == user_id)
    )
    return db.execute(stmt).unique().scalar_one_or_none()

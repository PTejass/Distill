from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db
from app.core.deps import get_current_user
from app.core.rate_limit import limiter
from app.models import User
from app.schemas.auth import ErrorOut
from app.schemas.submission import (
    SubmissionIn,
    SubmissionListOut,
    SubmissionOut,
    SubmissionSummaryOut,
)
from app.services.ai_service import GeminiAnalysisService
from app.services.submission_service import (
    create_submission_with_analysis,
    get_user_submission,
    list_user_submissions,
)

router = APIRouter(prefix="/submissions", tags=["submissions"])


def get_ai_service(request: Request) -> GeminiAnalysisService:
    """Retrieve the configured GeminiAnalysisService from app state."""
    return request.app.state.ai_service


@router.post(
    "",
    summary="Submit 10 texts for AI analysis",
    response_model=SubmissionOut,
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {"model": ErrorOut, "description": "Authentication required"},
        422: {"description": "Validation error (must be 10 texts of 150-250 words each)"},
        429: {"model": ErrorOut, "description": "Rate limit exceeded"},
        503: {"model": ErrorOut, "description": "AI service unavailable"},
        504: {"model": ErrorOut, "description": "AI service timed out"},
    },
)
@limiter.limit(lambda: get_settings().RATE_LIMIT_SUBMIT)
async def create_submission(
    request: Request,
    response: Response,
    body: SubmissionIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    ai_service: GeminiAnalysisService = Depends(get_ai_service),
) -> SubmissionOut:
    """Validate 10 texts, generate (or reuse cached) <=100-word analysis, and store atomically."""
    submission = await create_submission_with_analysis(
        db=db,
        user=current_user,
        raw_texts=body.texts,
        ai_service=ai_service,
    )
    return SubmissionOut.model_validate(submission)


@router.get(
    "",
    summary="List authenticated user's submission history",
    response_model=SubmissionListOut,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorOut, "description": "Authentication required"},
    },
)
def list_submissions(
    limit: int = Query(default=10, ge=1, le=50, description="Page size"),
    offset: int = Query(default=0, ge=0, description="Pagination offset"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SubmissionListOut:
    """Return paginated submission history for the logged-in user, newest first."""
    rows, total = list_user_submissions(db, current_user.id, limit=limit, offset=offset)
    return SubmissionListOut(
        items=[SubmissionSummaryOut.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{submission_id}",
    summary="Get a single submission and its analysis",
    response_model=SubmissionOut,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorOut, "description": "Authentication required"},
        404: {"model": ErrorOut, "description": "Submission not found"},
    },
)
def get_submission(
    submission_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SubmissionOut:
    """Return a single submission with ordered items and analysis (404 if not owned)."""
    submission = get_user_submission(db, current_user.id, submission_id)
    if submission is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Submission not found",
        )
    return SubmissionOut.model_validate(submission)

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from fastapi.responses import StreamingResponse

from app.core.config import get_settings
from app.core.deps import get_current_user, get_supabase_rest
from app.core.rate_limit import limiter
from app.schemas.auth import ErrorOut, UserOut
from app.schemas.submission import GenreStatsOut, SubmissionIn, SubmissionListOut, SubmissionOut
from app.services.ai_service import GeminiAnalysisService
from app.services.submission_service import (
    create_submission_with_analysis,
    delete_user_submission,
    get_user_genre_stats,
    get_user_submission,
    list_user_submissions,
    rerun_user_submission,
    stream_submission_with_analysis,
)
from app.services.supabase_rest import SupabaseRestClient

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
        503: {"model": ErrorOut, "description": "AI or database service unavailable"},
        504: {"model": ErrorOut, "description": "AI service timed out"},
    },
)
@limiter.limit(lambda: get_settings().RATE_LIMIT_SUBMIT)
async def create_submission(
    request: Request,
    response: Response,
    body: SubmissionIn,
    current_user: UserOut = Depends(get_current_user),
    rest: SupabaseRestClient = Depends(get_supabase_rest),
    ai_service: GeminiAnalysisService = Depends(get_ai_service),
) -> SubmissionOut:
    """Validate 10 texts, generate (or reuse cached) <=100-word analysis, and store atomically."""
    return await create_submission_with_analysis(
        rest=rest,
        user=current_user,
        raw_texts=body.texts,
        ai_service=ai_service,
    )


@router.post(
    "/stream",
    summary="Submit 10 texts and stream AI analysis via SSE",
    status_code=status.HTTP_200_OK,
    responses={
        200: {
            "content": {"text/event-stream": {"example": "event: chunk\ndata: {\"delta\":\"...\"}\n\nevent: done\ndata: {}\n\n"}},
            "description": "Server-Sent Events stream of analysis chunks followed by saved submission",
        },
        401: {"model": ErrorOut, "description": "Authentication required"},
        422: {"description": "Validation error (must be 10 texts of 150-250 words each)"},
        429: {"model": ErrorOut, "description": "Rate limit exceeded"},
    },
)
@limiter.limit(lambda: get_settings().RATE_LIMIT_SUBMIT)
async def stream_submission(
    request: Request,
    response: Response,
    body: SubmissionIn,
    current_user: UserOut = Depends(get_current_user),
    rest: SupabaseRestClient = Depends(get_supabase_rest),
    ai_service: GeminiAnalysisService = Depends(get_ai_service),
) -> StreamingResponse:
    """Validate 10 texts, stream Gemini output as SSE, and save atomically on completion."""
    return StreamingResponse(
        stream_submission_with_analysis(
            rest=rest,
            user=current_user,
            raw_texts=body.texts,
            ai_service=ai_service,
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.get(
    "",
    summary="List authenticated user's submission history",
    response_model=SubmissionListOut,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorOut, "description": "Authentication required"},
    },
)
async def list_submissions(
    limit: int = Query(default=10, ge=1, le=50, description="Page size"),
    offset: int = Query(default=0, ge=0, description="Pagination offset"),
    current_user: UserOut = Depends(get_current_user),
    rest: SupabaseRestClient = Depends(get_supabase_rest),
) -> SubmissionListOut:
    """Return paginated submission history for the logged-in user, newest first."""
    return await list_user_submissions(rest, current_user.id, limit=limit, offset=offset)


@router.get(
    "/stats",
    summary="Get per-genre submission counts for current user",
    response_model=GenreStatsOut,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorOut, "description": "Authentication required"},
    },
)
async def get_submission_stats(
    current_user: UserOut = Depends(get_current_user),
    rest: SupabaseRestClient = Depends(get_supabase_rest),
) -> GenreStatsOut:
    """Return submission counts across all 5 genres for the pentagonal stats chart."""
    return await get_user_genre_stats(rest, current_user.id)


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
async def get_submission(
    submission_id: UUID,
    current_user: UserOut = Depends(get_current_user),
    rest: SupabaseRestClient = Depends(get_supabase_rest),
) -> SubmissionOut:
    """Return a single submission with ordered items and analysis (404 if not owned)."""
    submission = await get_user_submission(rest, current_user.id, submission_id)
    if submission is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Submission not found",
        )
    return submission


@router.post(
    "/{submission_id}/rerun",
    summary="Re-run AI analysis on an existing submission",
    response_model=SubmissionOut,
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {"model": ErrorOut, "description": "Authentication required"},
        404: {"model": ErrorOut, "description": "Submission not found"},
        429: {"model": ErrorOut, "description": "Rate limit exceeded"},
        503: {"model": ErrorOut, "description": "AI or database service unavailable"},
        504: {"model": ErrorOut, "description": "AI service timed out"},
    },
)
@limiter.limit(lambda: get_settings().RATE_LIMIT_SUBMIT)
async def rerun_submission(
    submission_id: UUID,
    request: Request,
    response: Response,
    current_user: UserOut = Depends(get_current_user),
    rest: SupabaseRestClient = Depends(get_supabase_rest),
    ai_service: GeminiAnalysisService = Depends(get_ai_service),
) -> SubmissionOut:
    """Re-run Gemini on an existing submission's 10 texts (bypassing cache) and save a new entry."""
    submission = await rerun_user_submission(
        rest=rest,
        user=current_user,
        submission_id=submission_id,
        ai_service=ai_service,
    )
    if submission is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Submission not found",
        )
    return submission


@router.delete(
    "/{submission_id}",
    summary="Delete a submission and its analysis",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        401: {"model": ErrorOut, "description": "Authentication required"},
        404: {"model": ErrorOut, "description": "Submission not found"},
    },
)
async def delete_submission(
    submission_id: UUID,
    current_user: UserOut = Depends(get_current_user),
    rest: SupabaseRestClient = Depends(get_supabase_rest),
) -> Response:
    """Delete a user-owned submission (404 if not found or owned by another user)."""
    deleted = await delete_user_submission(rest, current_user.id, submission_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Submission not found",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from slowapi.errors import RateLimitExceeded

from app.core.config import get_settings
from app.core.rate_limit import limiter
from app.routers import auth, submissions
from app.services.ai_service import AITimeoutError, AIUnavailableError, GeminiAnalysisService
from app.services.supabase_auth import SupabaseAuthVerifier
from app.services.supabase_rest import DatabaseUnavailableError, SupabaseRestClient


class HealthResponse(BaseModel):
    """Health check response payload."""

    status: str = Field(..., examples=["ok"])


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()
    application = FastAPI(
        title="Text Analyzer API",
        description="Submit 10 texts (150–250 words each) for a concise <=100-word AI analysis.",
        version="0.1.0",
    )

    application.state.auth_verifier = SupabaseAuthVerifier(settings)
    application.state.supabase_rest = SupabaseRestClient(settings)
    application.state.ai_service = GeminiAnalysisService(settings)
    application.state.limiter = limiter

    @application.exception_handler(AIUnavailableError)
    async def ai_unavailable_handler(_: Request, exc: AIUnavailableError) -> JSONResponse:
        return JSONResponse(status_code=503, content={"detail": str(exc)})

    @application.exception_handler(AITimeoutError)
    async def ai_timeout_handler(_: Request, exc: AITimeoutError) -> JSONResponse:
        return JSONResponse(status_code=504, content={"detail": str(exc)})

    @application.exception_handler(DatabaseUnavailableError)
    async def db_unavailable_handler(_: Request, exc: DatabaseUnavailableError) -> JSONResponse:
        return JSONResponse(status_code=503, content={"detail": str(exc)})

    @application.exception_handler(RateLimitExceeded)
    async def rate_limit_handler(_: Request, exc: RateLimitExceeded) -> JSONResponse:
        return JSONResponse(
            status_code=429,
            content={"detail": f"Too many requests. Rate limit exceeded ({exc.detail})."},
        )

    allowed_origins = [
        origin.strip().rstrip("/")
        for origin in settings.FRONTEND_ORIGIN.split(",")
        if origin.strip()
    ]
    if allowed_origins:
        application.add_middleware(
            CORSMiddleware,
            allow_origins=allowed_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    application.include_router(auth.router)
    application.include_router(submissions.router)

    @application.get(
        "/health",
        tags=["health"],
        summary="Health check",
        response_model=HealthResponse,
        status_code=200,
    )
    def health_check() -> HealthResponse:
        """Return service health status."""
        return HealthResponse(status="ok")

    return application


app = create_app()

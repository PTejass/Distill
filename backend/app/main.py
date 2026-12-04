from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.routers import auth
from app.services.supabase_auth import SupabaseAuthVerifier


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

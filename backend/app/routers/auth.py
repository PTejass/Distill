from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import (
    AUTH_COOKIE_NAME,
    extract_access_token,
    get_auth_verifier,
    get_current_user,
    sync_user_profile,
)
from app.models import User
from app.schemas.auth import AuthCredentialsIn, AuthResponse, ErrorOut, UserOut
from app.services.supabase_auth import SupabaseAuthVerifier

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_auth_cookie(
    response: Response,
    token: str,
    *,
    secure: bool,
    max_age: int | None = None,
) -> None:
    """Set the httpOnly access_token cookie."""
    response.set_cookie(
        key=AUTH_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=secure,
        samesite="lax",
        max_age=max_age or 3600,
        path="/",
    )


def _extract_user_from_payload(data: dict[str, Any], fallback_email: str) -> tuple[UUID, str]:
    """Extract (user_id, email) from Supabase signup/login JSON."""
    raw_user = data.get("user") if isinstance(data.get("user"), dict) else data
    raw_id = raw_user.get("id") if isinstance(raw_user, dict) else None
    raw_email = (raw_user.get("email") if isinstance(raw_user, dict) else None) or fallback_email
    if not raw_id:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Invalid response from authentication service",
        )
    return UUID(str(raw_id)), str(raw_email)


@router.post(
    "/signup",
    summary="Create a new account",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        409: {"model": ErrorOut, "description": "Email already registered"},
        422: {"description": "Validation error"},
        503: {"model": ErrorOut, "description": "Authentication service unavailable"},
    },
)
async def signup(
    body: AuthCredentialsIn,
    response: Response,
    db: Session = Depends(get_db),
    verifier: SupabaseAuthVerifier = Depends(get_auth_verifier),
) -> AuthResponse:
    """Register a user in Supabase Auth, mirror profile locally, and set httpOnly cookie."""
    normalized_email = body.email.strip().lower()
    data = await verifier.signup(normalized_email, body.password)
    user_id, email = _extract_user_from_payload(data, normalized_email)
    user = sync_user_profile(db, user_id, email)

    access_token = data.get("access_token")
    if isinstance(access_token, str) and access_token:
        expires_in = data.get("expires_in")
        max_age = int(expires_in) if isinstance(expires_in, int) and expires_in > 0 else 3600
        _set_auth_cookie(response, access_token, secure=verifier.cookie_secure, max_age=max_age)

    return AuthResponse(
        user=UserOut.model_validate(user),
        requires_email_confirmation=not bool(access_token),
    )


@router.post(
    "/login",
    summary="Sign in with email and password",
    response_model=AuthResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorOut, "description": "Invalid email or password"},
        422: {"description": "Validation error"},
        503: {"model": ErrorOut, "description": "Authentication service unavailable"},
    },
)
async def login(
    body: AuthCredentialsIn,
    response: Response,
    db: Session = Depends(get_db),
    verifier: SupabaseAuthVerifier = Depends(get_auth_verifier),
) -> AuthResponse:
    """Authenticate via Supabase Auth and set the httpOnly session cookie."""
    normalized_email = body.email.strip().lower()
    data = await verifier.login(normalized_email, body.password)
    access_token = data.get("access_token")
    if not isinstance(access_token, str) or not access_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    user_id, email = _extract_user_from_payload(data, normalized_email)
    user = sync_user_profile(db, user_id, email)
    expires_in = data.get("expires_in")
    max_age = int(expires_in) if isinstance(expires_in, int) and expires_in > 0 else 3600
    _set_auth_cookie(response, access_token, secure=verifier.cookie_secure, max_age=max_age)

    return AuthResponse(user=UserOut.model_validate(user), requires_email_confirmation=False)


@router.post(
    "/logout",
    summary="Sign out and clear session cookie",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        401: {"model": ErrorOut, "description": "Authentication required"},
    },
)
async def logout(
    request: Request,
    response: Response,
    _: User = Depends(get_current_user),
    verifier: SupabaseAuthVerifier = Depends(get_auth_verifier),
) -> Response:
    """Revoke Supabase session (best-effort) and clear the httpOnly cookie."""
    token = extract_access_token(request)
    if token:
        await verifier.logout(token)
    response.delete_cookie(key=AUTH_COOKIE_NAME, path="/")
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get(
    "/me",
    summary="Get current authenticated user",
    response_model=UserOut,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorOut, "description": "Authentication required"},
    },
)
async def me(current_user: User = Depends(get_current_user)) -> UserOut:
    """Return the currently authenticated user's profile."""
    return UserOut.model_validate(current_user)

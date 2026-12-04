from uuid import UUID

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.models import User
from app.services.supabase_auth import SupabaseAuthVerifier

AUTH_COOKIE_NAME = "access_token"


def get_auth_verifier(request: Request) -> SupabaseAuthVerifier:
    """Retrieve the configured SupabaseAuthVerifier from app state."""
    return request.app.state.auth_verifier


def extract_access_token(request: Request) -> str | None:
    """Read access token from httpOnly cookie, falling back to Bearer header."""
    cookie_token = request.cookies.get(AUTH_COOKIE_NAME)
    if cookie_token:
        return cookie_token
    auth_header = request.headers.get("Authorization", "")
    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
        if token:
            return token
    return None


def sync_user_profile(db: Session, user_id: UUID, email: str) -> User:
    """Ensure a local public.users row exists for a Supabase Auth user."""
    normalized_email = email.strip().lower()
    user = db.get(User, user_id)
    if user is not None:
        if user.email != normalized_email:
            user.email = normalized_email
            db.commit()
            db.refresh(user)
        return user

    user = User(id=user_id, email=normalized_email)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


async def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
    verifier: SupabaseAuthVerifier = Depends(get_auth_verifier),
) -> User:
    """Authenticate request via Supabase Auth and return the local User row."""
    token = extract_access_token(request)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    supa_user = await verifier.verify(token)
    return sync_user_profile(db, supa_user.id, supa_user.email)

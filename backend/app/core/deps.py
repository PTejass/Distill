from uuid import UUID

from fastapi import Depends, HTTPException, Request, status

from app.schemas.auth import UserOut
from app.services.supabase_auth import SupabaseAuthVerifier
from app.services.supabase_rest import SupabaseRestClient

AUTH_COOKIE_NAME = "access_token"


def get_auth_verifier(request: Request) -> SupabaseAuthVerifier:
    """Retrieve the configured SupabaseAuthVerifier from app state."""
    return request.app.state.auth_verifier


def get_supabase_rest(request: Request) -> SupabaseRestClient:
    """Retrieve the configured SupabaseRestClient from app state."""
    return request.app.state.supabase_rest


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


async def sync_user_profile(
    rest: SupabaseRestClient,
    user_id: UUID,
    email: str,
) -> UserOut:
    """Upsert and return the public.users profile via Supabase PostgREST."""
    row = await rest.upsert_user(user_id, email)
    return UserOut.model_validate(row)


async def get_current_user(
    request: Request,
    verifier: SupabaseAuthVerifier = Depends(get_auth_verifier),
    rest: SupabaseRestClient = Depends(get_supabase_rest),
) -> UserOut:
    """Authenticate request via Supabase Auth and return the synced UserOut."""
    token = extract_access_token(request)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    supa_user = await verifier.verify(token)
    return await sync_user_profile(rest, supa_user.id, supa_user.email)

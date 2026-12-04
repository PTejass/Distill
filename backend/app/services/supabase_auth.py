import logging
from datetime import datetime
from typing import Any
from uuid import UUID

import httpx
from fastapi import HTTPException, status
from pydantic import BaseModel, ValidationError

from app.core.config import Settings

logger = logging.getLogger(__name__)


class SupabaseUser(BaseModel):
    """Minimal user identity returned by Supabase Auth."""

    id: UUID
    email: str
    created_at: datetime | None = None


class SupabaseAuthVerifier:
    """Async client for Supabase GoTrue Auth (/auth/v1/*)."""

    def __init__(
        self,
        settings: Settings,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._settings = settings
        self._transport = transport

    @property
    def cookie_secure(self) -> bool:
        """Whether auth cookies require HTTPS."""
        return self._settings.COOKIE_SECURE

    def _ensure_configured(self) -> tuple[str, str]:
        base_url = self._settings.SUPABASE_URL.strip().rstrip("/")
        anon_key = self._settings.SUPABASE_ANON_KEY.strip()
        if not base_url or not anon_key:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Authentication service is not configured",
            )
        return base_url, anon_key

    async def verify(self, token: str) -> SupabaseUser:
        """Validate an access token against Supabase /auth/v1/user."""
        base_url, anon_key = self._ensure_configured()
        try:
            async with httpx.AsyncClient(transport=self._transport, timeout=8.0) as client:
                response = await client.get(
                    f"{base_url}/auth/v1/user",
                    headers={
                        "apikey": anon_key,
                        "Authorization": f"Bearer {token}",
                    },
                )
        except httpx.HTTPError as exc:
            logger.warning("Supabase auth POST %s failed: %r", path, exc)
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Authentication service is unavailable",
            ) from exc

        if response.status_code in (401, 403):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired access token",
            )
        if not response.is_success:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Authentication service is unavailable",
            )

        try:
            return SupabaseUser.model_validate(response.json())
        except (ValueError, ValidationError) as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication response",
            ) from exc

    async def signup(self, email: str, password: str) -> dict[str, Any]:
        """Register a new user in Supabase Auth."""
        return await self._post(
            "/auth/v1/signup",
            {"email": email, "password": password},
            is_signup=True,
        )

    async def login(self, email: str, password: str) -> dict[str, Any]:
        """Authenticate with email and password via Supabase Auth."""
        return await self._post(
            "/auth/v1/token?grant_type=password",
            {"email": email, "password": password},
            is_login=True,
        )

    async def logout(self, token: str) -> None:
        """Best-effort session revocation on Supabase Auth."""
        base_url, anon_key = self._ensure_configured()
        try:
            async with httpx.AsyncClient(transport=self._transport, timeout=8.0) as client:
                await client.post(
                    f"{base_url}/auth/v1/logout",
                    headers={
                        "apikey": anon_key,
                        "Authorization": f"Bearer {token}",
                    },
                )
        except httpx.HTTPError:
            return

    async def _post(
        self,
        path: str,
        payload: dict[str, Any],
        *,
        is_signup: bool = False,
        is_login: bool = False,
    ) -> dict[str, Any]:
        base_url, anon_key = self._ensure_configured()
        try:
            async with httpx.AsyncClient(transport=self._transport, timeout=12.0) as client:
                response = await client.post(
                    f"{base_url}{path}",
                    headers={
                        "apikey": anon_key,
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
        except httpx.HTTPError as exc:
            logger.warning("Supabase auth POST %s failed: %r", path, exc)
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Authentication service is unavailable",
            ) from exc

        if response.is_success:
            return response.json()
        raise self._map_supabase_error(response, is_signup=is_signup, is_login=is_login)

    @staticmethod
    def _map_supabase_error(
        response: httpx.Response,
        *,
        is_signup: bool = False,
        is_login: bool = False,
    ) -> HTTPException:
        message = "Authentication failed"
        error_code = ""
        try:
            body = response.json()
            if isinstance(body, dict):
                raw = body.get("msg") or body.get("error_description") or body.get("message")
                if isinstance(raw, str) and raw.strip():
                    message = raw.strip()
                code = body.get("error_code") or body.get("code") or ""
                if isinstance(code, str):
                    error_code = code.lower()
        except ValueError:
            pass

        lowered = message.lower()
        if is_signup and (
            "already registered" in lowered
            or "already exists" in lowered
            or error_code == "user_already_exists"
        ):
            return HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists",
            )

        if is_login and (
            response.status_code in (400, 401)
            or "invalid login" in lowered
            or error_code == "invalid_credentials"
        ):
            return HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )

        if response.status_code == 429:
            return HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=message,
            )

        if 400 <= response.status_code < 500:
            return HTTPException(status_code=response.status_code, detail=message)

        return HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service is unavailable",
        )

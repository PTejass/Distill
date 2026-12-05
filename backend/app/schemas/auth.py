from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class AuthCredentialsIn(BaseModel):
    """Email and password payload for signup and login."""

    email: EmailStr = Field(..., examples=["alex@example.com"])
    password: str = Field(..., min_length=8, max_length=128, examples=["StrongPass123"])


class UserOut(BaseModel):
    """Public user profile returned by auth endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    username: str | None = None
    created_at: datetime


class UserUpdateIn(BaseModel):
    """Payload to update the authenticated user's username."""

    username: str = Field(..., min_length=2, max_length=40, examples=["alex_dev"])


class AuthResponse(BaseModel):
    """Response returned after successful signup or login."""

    user: UserOut
    requires_email_confirmation: bool = False


class ErrorOut(BaseModel):
    """Standard error payload."""

    detail: str

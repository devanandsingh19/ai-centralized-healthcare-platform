"""Pydantic DTO schemas for Authentication endpoints (Login, Refresh, Logout, Me)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.schemas.security.role import RoleRead


class LoginRequest(BaseModel):
    """Request payload for user authentication."""

    email: EmailStr = Field(..., description="User account email address")
    password: str = Field(..., min_length=1, description="Account password")


class TokenResponse(BaseModel):
    """Response payload returning access and refresh JWT tokens."""

    access_token: str = Field(..., description="Signed JWT access token")
    refresh_token: str = Field(..., description="Refresh token string")
    token_type: str = Field("bearer", description="Token type header value")
    expires_in: int = Field(..., description="Access token validity duration in seconds")


class RefreshTokenRequest(BaseModel):
    """Request payload for refreshing expired access tokens."""

    refresh_token: str = Field(..., description="Active refresh token")


class LogoutRequest(BaseModel):
    """Request payload for session termination and token revocation."""

    refresh_token: Optional[str] = Field(None, description="Refresh token to invalidate")


class UserMeResponse(BaseModel):
    """Detailed profile response for current authenticated user."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    first_name: str
    last_name: str
    phone: Optional[str] = None
    avatar_url: Optional[str] = None
    status: str
    hospital_id: Optional[uuid.UUID] = None
    is_mfa_enabled: bool = False
    email_verified_at: Optional[datetime] = None
    last_login_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    roles: list[RoleRead] = []
    permissions: list[str] = Field(
        default=[], description="Flattened list of granted 'resource:action' permissions"
    )

"""Pydantic DTO schemas for Authentication & Account Management endpoints."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

from app.schemas.security.role import RoleRead


class UserRegisterRequest(BaseModel):
    """Request payload for user self-registration."""

    email: EmailStr = Field(..., description="User account email address")
    password: str = Field(..., min_length=8, max_length=128, description="Raw plain text password")
    first_name: str = Field(..., max_length=100, description="First name")
    last_name: str = Field(..., max_length=100, description="Last name")
    phone: Optional[str] = Field(None, max_length=20, description="Contact phone number")


class SessionRead(BaseModel):
    """Response DTO for an active user login session."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID = Field(..., description="Session ID (Refresh token record UUID)")
    ip_address: Optional[str] = Field(None, description="Client IP address")
    user_agent: Optional[str] = Field(None, description="Client browser user-agent string")
    created_at: datetime = Field(..., description="Session creation timestamp")
    expires_at: datetime = Field(..., description="Session expiration timestamp")


class LoginRequest(BaseModel):
    """Request payload for user authentication."""

    email: str = Field(..., description="User account email address or username")
    password: str = Field(..., min_length=1, description="Account password")

    @model_validator(mode="before")
    @classmethod
    def allow_username_alias(cls, data: Any) -> Any:
        if isinstance(data, dict):
            if "username" in data and ("email" not in data or not data.get("email")):
                data["email"] = data["username"]
        return data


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
    email: str
    first_name: str
    last_name: str
    phone: Optional[str] = None
    avatar_url: Optional[str] = None
    status: str
    hospital_id: Optional[uuid.UUID] = None
    patient_id: Optional[uuid.UUID] = None
    is_mfa_enabled: bool = False
    email_verified_at: Optional[datetime] = None
    last_login_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    roles: list[RoleRead] = []
    permissions: list[str] = Field(
        default=[], description="Flattened list of granted 'resource:action' permissions"
    )


class ForgotPasswordRequest(BaseModel):
    """Request schema for initiating password recovery."""

    email: EmailStr = Field(..., description="Registered account email address")


class ResetPasswordRequest(BaseModel):
    """Request schema for completing password reset with action token."""

    token: str = Field(..., description="Password reset action token")
    new_password: str = Field(..., min_length=8, max_length=128, description="New strong password")


class ChangePasswordRequest(BaseModel):
    """Request schema for authenticated password change."""

    current_password: str = Field(..., min_length=1, description="Current account password")
    new_password: str = Field(..., min_length=8, max_length=128, description="New strong password")


class VerifyEmailRequest(BaseModel):
    """Request schema for email verification using token."""

    token: str = Field(..., description="Email verification action token")


class ResendVerificationRequest(BaseModel):
    """Request schema for resending email verification link."""

    email: EmailStr = Field(..., description="Registered account email address")


class PasswordStrengthCheckRequest(BaseModel):
    """Request schema for checking password complexity."""

    password: str = Field(..., description="Password string to analyze")


class PasswordStrengthResponse(BaseModel):
    """Response schema returning password strength evaluation."""

    is_valid: bool = Field(..., description="Whether password satisfies all strength rules")
    score: int = Field(..., ge=0, le=100, description="Password strength score (0-100)")
    errors: list[str] = Field(
        default_factory=list, description="Validation error messages if invalid"
    )

"""
User Profile & Preferences API Endpoints.

Provides authenticated user profile, avatar upload, and preference settings operations:
- GET  /api/v1/profile              (Get Current User Profile & Preferences)
- PUT  /api/v1/profile              (Create or Update Current User Profile)
- POST /api/v1/profile/picture      (Upload Profile Picture)
- PUT  /api/v1/profile/preferences  (Update Timezone, Language & Notification Settings)
"""

from __future__ import annotations

import logging
import os
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.security import User, UserProfile
from app.schemas.security import (
    ProfilePictureUploadResponse,
    UserPreferencesRead,
    UserPreferencesUpdate,
    UserProfileRead,
    UserProfileUpdate,
)
from app.security import get_current_active_user

logger = logging.getLogger("app.api.v1.profile")

router = APIRouter(prefix="/profile", tags=["User Profile & Preferences"])

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}
MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB
UPLOAD_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../../uploads/avatars"))


async def _get_or_create_user_profile(db: AsyncSession, user: User) -> UserProfile:
    """Helper function to load or initialize UserProfile for authenticated user."""
    stmt = (
        select(User)
        .options(selectinload(User.profile))
        .where(User.id == user.id, User.is_deleted.is_(False))
    )
    res = await db.execute(stmt)
    loaded_user = res.scalar_one_or_none()
    if not loaded_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Authenticated user account not found",
        )

    if not loaded_user.profile:
        new_profile = UserProfile(
            user_id=user.id,
            timezone="UTC",
            language="en",
            notification_settings={"email": True, "sms": False, "in_app": True},
        )
        db.add(new_profile)
        await db.commit()
        await db.refresh(new_profile)
        return new_profile

    return loaded_user.profile


@router.get(
    "",
    response_model=UserProfileRead,
    summary="Get Current User Profile",
    description="Retrieve personal, professional, and preference profile details for authenticated user.",
)
async def get_my_profile(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> UserProfileRead:
    """Get current user's profile and preference settings."""
    profile = await _get_or_create_user_profile(db, current_user)
    return profile


@router.put(
    "",
    response_model=UserProfileRead,
    summary="Update Current User Profile",
    description="Create or update profile attributes (title, bio, specialization, address, etc.) for authenticated user.",
)
async def update_my_profile(
    body: UserProfileUpdate,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> UserProfileRead:
    """Update current user's profile attributes."""
    profile = await _get_or_create_user_profile(db, current_user)

    if body.title is not None:
        profile.title = body.title
    if body.bio is not None:
        profile.bio = body.bio
    if body.specialization is not None:
        profile.specialization = body.specialization
    if body.license_number is not None:
        profile.license_number = body.license_number
    if body.qualification is not None:
        profile.qualification = body.qualification
    if body.experience_years is not None:
        profile.experience_years = body.experience_years
    if body.department_id is not None:
        profile.department_id = body.department_id
    if body.address is not None:
        profile.address = body.address
    if body.city is not None:
        profile.city = body.city
    if body.state is not None:
        profile.state = body.state
    if body.country is not None:
        profile.country = body.country
    if body.postal_code is not None:
        profile.postal_code = body.postal_code
    if body.emergency_contact_name is not None:
        profile.emergency_contact_name = body.emergency_contact_name
    if body.emergency_contact_phone is not None:
        profile.emergency_contact_phone = body.emergency_contact_phone
    if body.date_of_birth is not None:
        profile.date_of_birth = body.date_of_birth
    if body.gender is not None:
        profile.gender = body.gender
    if body.timezone is not None:
        profile.timezone = body.timezone
    if body.language is not None:
        profile.language = body.language
    if body.notification_settings is not None:
        profile.notification_settings = body.notification_settings

    profile.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(profile)
    return profile


@router.post(
    "/picture",
    response_model=ProfilePictureUploadResponse,
    summary="Upload Profile Picture",
    description="Upload profile avatar picture (JPG/PNG/WEBP, max 5MB) for authenticated user.",
)
async def upload_profile_picture(
    file: Annotated[UploadFile, File(description="Image file (JPG, PNG, WEBP, GIF)")],
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ProfilePictureUploadResponse:
    """Upload and store profile avatar picture locally."""
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid image content-type '{file.content_type}'. Allowed types: JPG, PNG, WEBP, GIF",
        )

    content = await file.read()
    if len(content) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File size exceeds maximum limit of {MAX_FILE_SIZE_BYTES // (1024 * 1024)}MB",
        )

    os.makedirs(UPLOAD_DIR, exist_ok=True)
    ext = os.path.splitext(file.filename or "")[1].lower() or ".jpg"
    filename = f"avatar_{current_user.id}_{int(datetime.now(timezone.utc).timestamp())}{ext}"
    filepath = os.path.join(UPLOAD_DIR, filename)

    with open(filepath, "wb") as f:
        f.write(content)

    avatar_url = f"/static/uploads/avatars/{filename}"

    # Update User model avatar_url
    stmt = select(User).where(User.id == current_user.id, User.is_deleted.is_(False))
    user_obj = (await db.execute(stmt)).scalar_one_or_none()
    if user_obj:
        user_obj.avatar_url = avatar_url
        user_obj.updated_at = datetime.now(timezone.utc)
        await db.commit()

    return ProfilePictureUploadResponse(
        message="Profile picture uploaded successfully",
        avatar_url=avatar_url,
        filename=filename,
    )


@router.put(
    "/preferences",
    response_model=UserPreferencesRead,
    summary="Update User Preferences",
    description="Update timezone, language, and notification settings for authenticated user.",
)
async def update_my_preferences(
    body: UserPreferencesUpdate,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> UserPreferencesRead:
    """Update timezone, language code, and notification channel settings."""
    profile = await _get_or_create_user_profile(db, current_user)

    if body.timezone is not None:
        profile.timezone = body.timezone
    if body.language is not None:
        profile.language = body.language
    if body.notification_settings is not None:
        current_settings = dict(profile.notification_settings or {})
        current_settings.update(body.notification_settings)
        profile.notification_settings = current_settings

    profile.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(profile)

    return UserPreferencesRead(
        timezone=profile.timezone or "UTC",
        language=profile.language or "en",
        notification_settings=profile.notification_settings or {},
    )

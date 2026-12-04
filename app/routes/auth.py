from datetime import timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db.database import get_session
from app.db.models import UserRow
from app.schemas import LoginRequest, TokenResponse, UserResponse
from app.security import create_access_token, verify_password_or_dummy


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(
    credentials: LoginRequest,
    session: Annotated[Session, Depends(get_session, scope="function")],
) -> TokenResponse:
    user = session.scalar(
        select(UserRow).where(UserRow.username == credentials.username)
    )
    password_matches = verify_password_or_dummy(
        credentials.password.get_secret_value(),
        user.hashed_password if user is not None else None,
    )
    if user is None or not user.is_active or not password_matches:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return TokenResponse(access_token=create_access_token(user.username))


@router.get("/me", response_model=UserResponse)
def current_user_profile(
    user: Annotated[UserRow, Depends(get_current_user)],
) -> UserResponse:
    created_at = user.created_at
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    return UserResponse(
        username=user.username,
        role=user.role,
        is_active=user.is_active,
        created_at=created_at,
    )
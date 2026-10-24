from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.user import RefreshRequest, TokenResponse, UserPublic, UserRegister, UserLogin
from app.services.auth import login_user, refresh_tokens, register_user

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
async def register(payload: UserRegister, db: AsyncSession = Depends(get_db)):
    """
    Create a new user account.

    - **username**: 3–50 characters, unique
    - **email**: valid email, unique
    - **password**: min 8 chars, must contain uppercase and a digit
    """
    user = await register_user(payload, db)
    return user


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login and obtain JWT tokens",
)
async def login(payload: UserLogin, db: AsyncSession = Depends(get_db)):
    """
    Authenticate with username and password.

    Returns a short-lived **access token** (30 min) and a long-lived **refresh token** (7 days).
    """
    return await login_user(payload, db)


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Refresh access token",
)
async def refresh(payload: RefreshRequest, db: AsyncSession = Depends(get_db)):
    """
    Exchange a valid refresh token for a new access + refresh token pair.
    """
    return await refresh_tokens(payload.refresh_token, db)

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.logging import get_logger
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_access_token,
    verify_password,
    verify_refresh_token,
)
from app.models.user import User
from app.schemas.user import TokenResponse, UserLogin, UserRegister

logger = get_logger(__name__)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


async def register_user(payload: UserRegister, db: AsyncSession) -> User:
    logger.info("AUTH | register | attempt | username=%s email=%s", payload.username, payload.email)

    # Check username uniqueness
    result = await db.execute(select(User).where(User.username == payload.username))
    if result.scalar_one_or_none():
        logger.warning("AUTH | register | conflict | username=%s already exists", payload.username)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already registered",
        )

    # Check email uniqueness
    result = await db.execute(select(User).where(User.email == payload.email))
    if result.scalar_one_or_none():
        logger.warning("AUTH | register | conflict | email=%s already exists", payload.email)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    user = User(
        username=payload.username,
        email=payload.email,
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)

    logger.info(
        "AUTH | register | success | user_id=%d username=%s email=%s",
        user.id, user.username, user.email,
    )
    return user


async def login_user(payload: UserLogin, db: AsyncSession) -> TokenResponse:
    logger.info("AUTH | login | attempt | username=%s", payload.username)

    result = await db.execute(select(User).where(User.username == payload.username))
    user = result.scalar_one_or_none()

    if not user or not verify_password(payload.password, user.hashed_password):
        logger.warning("AUTH | login | failed | username=%s (bad credentials)", payload.username)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        logger.warning("AUTH | login | failed | user_id=%d username=%s (inactive)", user.id, user.username)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive account",
        )

    tokens = TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )
    logger.info("AUTH | login | success | user_id=%d username=%s", user.id, user.username)
    return tokens


async def refresh_tokens(refresh_token: str, db: AsyncSession) -> TokenResponse:
    logger.info("AUTH | refresh | attempt")
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired refresh token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        user_id = verify_refresh_token(refresh_token)
    except JWTError as exc:
        logger.warning("AUTH | refresh | failed | invalid token: %s", exc)
        raise credentials_exception

    result = await db.execute(select(User).where(User.id == int(user_id)))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        logger.warning("AUTH | refresh | failed | user_id=%s not found or inactive", user_id)
        raise credentials_exception

    tokens = TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )
    logger.info("AUTH | refresh | success | user_id=%d username=%s", user.id, user.username)
    return tokens


# ---------------------------------------------------------------------------
# Dependency: get current authenticated user
# ---------------------------------------------------------------------------

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        user_id = verify_access_token(token)
    except JWTError as exc:
        logger.warning("AUTH | token | invalid: %s", exc)
        raise credentials_exception

    result = await db.execute(select(User).where(User.id == int(user_id)))
    user = result.scalar_one_or_none()
    if not user:
        logger.warning("AUTH | token | user_id=%s not found", user_id)
        raise credentials_exception
    if not user.is_active:
        logger.warning("AUTH | token | user_id=%d is inactive", user.id)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive account",
        )

    logger.debug("AUTH | token | valid | user_id=%d username=%s", user.id, user.username)
    return user

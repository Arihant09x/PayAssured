"""Authentication, HttpOnly refresh cookie + CSRF, token revocation, and user management."""

import secrets
from typing import Any

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.permissions import UserRole
from app.dependencies.auth import get_access_token_payload, get_current_user, require_roles
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    LogoutRequest,
    RefreshTokenRequest,
    TokenResponse,
    UserCreate,
    UserSummary,
)
from app.schemas.common import ApiResponse, MessagePayload
from app.services.auth_service import AuthService
from app.utils.exceptions import AuthenticationError

router = APIRouter(prefix="/auth", tags=["Authentication"])

REFRESH_COOKIE_NAME = "payassured_refresh_token"
CSRF_COOKIE_NAME = "payassured_csrf"


def _set_auth_cookies(response: Response, refresh_token: str) -> None:
    settings = get_settings()
    secure_cookie = settings.app_env == "production"
    max_age = settings.refresh_token_expire_days * 24 * 60 * 60
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=secure_cookie,
        samesite="lax",
        max_age=max_age,
        path="/api/v1/auth",
    )
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=secrets.token_urlsafe(24),
        httponly=False,
        secure=secure_cookie,
        samesite="lax",
        max_age=max_age,
        path="/",
    )


def _clear_auth_cookies(response: Response) -> None:
    response.delete_cookie(key=REFRESH_COOKIE_NAME, path="/api/v1/auth")
    response.delete_cookie(key=CSRF_COOKIE_NAME, path="/")


@router.post("/login", response_model=ApiResponse[TokenResponse])
def login(
    payload: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> ApiResponse[TokenResponse]:
    tokens = AuthService(db).authenticate(payload.email, payload.password)
    _set_auth_cookies(response, tokens.refresh_token)
    return ApiResponse(message="Signed in successfully", data=tokens)


@router.post("/refresh", response_model=ApiResponse[TokenResponse])
def refresh_token(
    request: Request,
    response: Response,
    payload: RefreshTokenRequest | None = None,
    db: Session = Depends(get_db),
) -> ApiResponse[TokenResponse]:
    token_value = payload.refresh_token if payload else None
    if not token_value:
        cookie_token = request.cookies.get(REFRESH_COOKIE_NAME)
        if not cookie_token:
            raise AuthenticationError(
                "Refresh token missing",
                error_code="INVALID_REFRESH_TOKEN",
            )
        csrf_cookie = request.cookies.get(CSRF_COOKIE_NAME)
        csrf_header = request.headers.get("X-CSRF-Token")
        if not csrf_cookie or not csrf_header or not secrets.compare_digest(csrf_cookie, csrf_header):
            raise AuthenticationError(
                "CSRF token validation failed",
                error_code="CSRF_VALIDATION_FAILED",
            )
        token_value = cookie_token

    tokens = AuthService(db).refresh_tokens(token_value)
    _set_auth_cookies(response, tokens.refresh_token)
    return ApiResponse(message="Token refreshed successfully", data=tokens)


@router.post("/logout", response_model=ApiResponse[MessagePayload])
def logout(
    request: Request,
    response: Response,
    payload: LogoutRequest | None = None,
    access_payload: dict[str, Any] = Depends(get_access_token_payload),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[MessagePayload]:
    _ = current_user
    refresh_val = (payload.refresh_token if payload else None) or request.cookies.get(REFRESH_COOKIE_NAME)
    AuthService(db).logout(access_payload, refresh_token=refresh_val)
    _clear_auth_cookies(response)
    return ApiResponse(
        message="Logged out successfully",
        data=MessagePayload(detail="Access and refresh tokens invalidated"),
    )


@router.get("/me", response_model=ApiResponse[UserSummary])
def get_me(current_user: User = Depends(get_current_user)) -> ApiResponse[UserSummary]:
    return ApiResponse(
        message="Authenticated user retrieved",
        data=UserSummary.model_validate(current_user),
    )


@router.get("/users", response_model=ApiResponse[list[UserSummary]])
def list_users(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN)),
) -> ApiResponse[list[UserSummary]]:
    return ApiResponse(
        message="Users retrieved successfully",
        data=AuthService(db).list_users(),
    )


@router.post("/users", response_model=ApiResponse[UserSummary], status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> ApiResponse[UserSummary]:
    user = AuthService(db).create_user(payload, actor_user_id=current_user.id)
    return ApiResponse(message="User created successfully", data=user)

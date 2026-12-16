"""FastAPI authentication, token revocation, and role-based authorization dependencies."""

from typing import Any
from uuid import UUID

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import UserRole, has_required_role
from app.core.security import decode_token
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.utils.exceptions import AuthenticationError, AuthorizationError

bearer_scheme = HTTPBearer(auto_error=False)


def get_access_token_payload(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict[str, Any]:
    """Decode and validate the Bearer JWT access token."""
    if not credentials or credentials.scheme.lower() != "bearer":
        raise AuthenticationError("Authentication required", error_code="AUTHENTICATION_REQUIRED")

    try:
        return decode_token(credentials.credentials, expected_type="access")
    except InvalidTokenError as exc:
        raise AuthenticationError("Invalid or expired access token", error_code="INVALID_TOKEN") from exc


def get_current_user(
    payload: dict[str, Any] = Depends(get_access_token_payload),
    db: Session = Depends(get_db),
) -> User:
    """Resolve and verify the currently authenticated active user and token non-revocation."""
    try:
        user_id = UUID(str(payload["sub"]))
        jti = str(payload["jti"])
    except (KeyError, ValueError) as exc:
        raise AuthenticationError("Malformed access token", error_code="INVALID_TOKEN") from exc

    users = UserRepository(db)
    if users.is_token_revoked(jti):
        raise AuthenticationError("Session token has been revoked", error_code="TOKEN_REVOKED")

    user = users.get_by_id(user_id)
    if not user or not user.is_active:
        raise AuthenticationError("User account not found or inactive", error_code="ACCOUNT_DISABLED")
    return user


def require_roles(*allowed_roles: UserRole):
    """Dependency factory enforcing that the current user holds one of allowed_roles."""

    def _checker(current_user: User = Depends(get_current_user)) -> User:
        if not has_required_role(current_user.role.value, allowed_roles):
            raise AuthorizationError(
                "You do not have permission to perform this action",
                error_code="INSUFFICIENT_PERMISSIONS",
            )
        return current_user

    return _checker

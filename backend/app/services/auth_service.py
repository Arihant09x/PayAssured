"""Authentication, token revocation, and user lifecycle service."""

from datetime import UTC, datetime
from uuid import UUID

from jwt import InvalidTokenError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    needs_password_rehash,
    verify_password,
)
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import TokenResponse, UserCreate, UserSummary
from app.services.audit_service import AuditService
from app.utils.exceptions import AuthenticationError, ConflictError


class AuthService:
    """Handles login, token refresh, logout revocation, and user creation."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)
        self.audit = AuditService(db)

    def authenticate(self, email: str, password: str) -> TokenResponse:
        """Authenticate a user by email/password and issue access & refresh JWTs."""
        user = self.users.get_by_email(email)
        if not user or not verify_password(password, user.hashed_password):
            raise AuthenticationError("Invalid email or password", error_code="INVALID_CREDENTIALS")
        if not user.is_active:
            raise AuthenticationError("Account is disabled", error_code="ACCOUNT_DISABLED")

        if needs_password_rehash(user.hashed_password):
            user.hashed_password = hash_password(password)

        user.last_login_at = datetime.now(UTC)
        self.audit.record(
            actor_user_id=user.id,
            action="login",
            entity_type="user",
            entity_id=user.id,
            summary=f"User {user.email} signed in",
        )
        self.db.commit()
        self.db.refresh(user)
        return self._build_token_response(user)

    def refresh_tokens(self, refresh_token: str) -> TokenResponse:
        """Validate a non-revoked refresh token, rotate it, and issue a fresh pair."""
        try:
            payload = decode_token(refresh_token, expected_type="refresh")
            user_id = UUID(str(payload["sub"]))
            jti = str(payload["jti"])
            exp_ts = int(payload["exp"])
        except (InvalidTokenError, KeyError, ValueError) as exc:
            raise AuthenticationError("Invalid or expired refresh token", error_code="INVALID_REFRESH_TOKEN") from exc

        if self.users.is_token_revoked(jti):
            raise AuthenticationError("Refresh token has been revoked", error_code="TOKEN_REVOKED")

        user = self.users.get_by_id(user_id)
        if not user or not user.is_active:
            raise AuthenticationError("User account unavailable", error_code="ACCOUNT_DISABLED")

        # Rotate refresh token by revoking the consumed JTI
        self.users.revoke_token(
            jti=jti,
            token_type="refresh",
            user_id=user.id,
            expires_at=datetime.fromtimestamp(exp_ts, tz=UTC),
        )
        self.db.commit()
        return self._build_token_response(user)

    def logout(self, access_payload: dict, refresh_token: str | None = None) -> None:
        """Invalidate the current access token (and optional refresh token) in PostgreSQL."""
        user_id = UUID(str(access_payload["sub"]))
        if "jti" in access_payload and "exp" in access_payload:
            self.users.revoke_token(
                jti=str(access_payload["jti"]),
                token_type="access",
                user_id=user_id,
                expires_at=datetime.fromtimestamp(int(access_payload["exp"]), tz=UTC),
            )

        if refresh_token:
            try:
                refresh_payload = decode_token(refresh_token, expected_type="refresh")
                if "jti" in refresh_payload and "exp" in refresh_payload:
                    self.users.revoke_token(
                        jti=str(refresh_payload["jti"]),
                        token_type="refresh",
                        user_id=UUID(str(refresh_payload["sub"])),
                        expires_at=datetime.fromtimestamp(int(refresh_payload["exp"]), tz=UTC),
                    )
            except (InvalidTokenError, KeyError, ValueError):
                pass

        self.audit.record(
            actor_user_id=user_id,
            action="logout",
            entity_type="user",
            entity_id=user_id,
            summary="User signed out and revoked session token(s)",
        )
        self.db.commit()

    def list_users(self) -> list[UserSummary]:
        return [UserSummary.model_validate(u) for u in self.users.list_users()]

    def create_user(self, payload: UserCreate, actor_user_id: UUID | None = None) -> UserSummary:
        """Register a new user account with Argon2id password hashing."""
        normalized_email = payload.email.lower().strip()
        if self.users.get_by_email(normalized_email):
            raise ConflictError(
                f"User with email '{normalized_email}' already exists",
                error_code="DUPLICATE_EMAIL",
            )

        user = User(
            full_name=payload.full_name.strip(),
            email=normalized_email,
            hashed_password=hash_password(payload.password),
            role=payload.role,
            is_active=True,
        )
        self.users.add(user)
        self.audit.record(
            actor_user_id=actor_user_id,
            action="create",
            entity_type="user",
            entity_id=user.id,
            summary=f"Created user account {user.email} ({user.role.value})",
        )
        self.db.commit()
        self.db.refresh(user)
        return UserSummary.model_validate(user)

    def _build_token_response(self, user: User) -> TokenResponse:
        settings = get_settings()
        return TokenResponse(
            access_token=create_access_token(user.id, user.role.value),
            refresh_token=create_refresh_token(user.id, user.role.value),
            expires_in=settings.access_token_expire_minutes * 60,
            user=UserSummary.model_validate(user),
        )

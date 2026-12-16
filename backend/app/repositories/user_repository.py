"""User and token revocation repository."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import RevokedToken, User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, User)

    def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email.lower().strip())
        return self.db.execute(stmt).scalar_one_or_none()

    def list_users(self) -> list[User]:
        stmt = select(User).order_by(User.created_at.desc())
        return list(self.db.execute(stmt).scalars().all())

    def is_token_revoked(self, jti: str) -> bool:
        stmt = select(RevokedToken.id).where(RevokedToken.jti == jti).limit(1)
        return self.db.execute(stmt).scalar_one_or_none() is not None

    def revoke_token(
        self,
        *,
        jti: str,
        token_type: str,
        user_id: UUID,
        expires_at: datetime,
    ) -> RevokedToken | None:
        if self.is_token_revoked(jti):
            return None
        entry = RevokedToken(
            jti=jti,
            token_type=token_type,
            user_id=user_id,
            expires_at=expires_at,
        )
        self.db.add(entry)
        self.db.flush()
        return entry

"""Explicit CLI command to bootstrap the default admin user using Argon2 hashing."""

import logging
import sys

from app.core.config import get_settings
from app.core.database import db_session_scope
from app.core.permissions import UserRole
from app.core.security import hash_password
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.services.audit_service import AuditService

logger = logging.getLogger(__name__)


def init_admin() -> None:
    """Create or verify the bootstrap administrator account from environment config."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    settings = get_settings()

    if not settings.admin_password or len(settings.admin_password) < 8:
        logger.error("ADMIN_PASSWORD must be configured in environment with at least 8 characters.")
        sys.exit(1)

    normalized_email = settings.admin_email.lower().strip()

    with db_session_scope() as db:
        repo = UserRepository(db)
        existing = repo.get_by_email(normalized_email)
        if existing:
            logger.info("Admin account already exists for %s (role=%s).", normalized_email, existing.role.value)
            return

        admin_user = User(
            full_name=settings.admin_name.strip(),
            email=normalized_email,
            hashed_password=hash_password(settings.admin_password),
            role=UserRole.ADMIN,
            is_active=True,
        )
        repo.add(admin_user)
        AuditService(db).record(
            actor_user_id=admin_user.id,
            action="create",
            entity_type="user",
            entity_id=admin_user.id,
            summary=f"Bootstrapped initial administrator account {normalized_email}",
        )
        logger.info("Created default administrator account for %s.", normalized_email)


if __name__ == "__main__":
    init_admin()

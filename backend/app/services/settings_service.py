"""Organization settings and monthly budget configuration service."""

from uuid import UUID

from sqlalchemy.orm import Session

from app.models.setting import OrganizationSetting
from app.repositories.governance_repository import SettingsRepository
from app.schemas.setting import SettingsResponse, SettingsUpdate
from app.services.audit_service import AuditService


class SettingsService:
    """Manages singleton organization settings such as budget and alert windows."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = SettingsRepository(db)
        self.audit = AuditService(db)

    def get_or_initialize_settings(self) -> OrganizationSetting:
        """Return existing settings row or initialize defaults idempotently."""
        settings = self.repo.get_singleton()
        if settings is None:
            settings = OrganizationSetting()
            self.repo.add(settings)
            self.db.commit()
            self.db.refresh(settings)
        return settings

    def get_settings(self) -> SettingsResponse:
        settings = self.get_or_initialize_settings()
        return SettingsResponse.model_validate(settings)

    def update_settings(self, payload: SettingsUpdate, actor_user_id: UUID | None) -> SettingsResponse:
        settings = self.get_or_initialize_settings()
        updates = payload.model_dump(exclude_unset=True)
        for field, value in updates.items():
            setattr(settings, field, value.strip() if isinstance(value, str) else value)
        settings.updated_by_user_id = actor_user_id

        self.audit.record(
            actor_user_id=actor_user_id,
            action="settings_update",
            entity_type="setting",
            entity_id=settings.id,
            summary="Updated organization IT budget and alert settings",
            details={"updated_fields": list(updates.keys())},
        )
        self.db.commit()
        self.db.refresh(settings)
        return SettingsResponse.model_validate(settings)

"""Generic base repository providing common CRUD and pagination operations."""

from typing import Generic, TypeVar
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import Base

ModelT = TypeVar("ModelT", bound=Base)


class BaseRepository(Generic[ModelT]):
    """Reusable SQLAlchemy 2.0 repository base class."""

    def __init__(self, db: Session, model: type[ModelT]) -> None:
        self.db = db
        self.model = model

    def get_by_id(self, record_id: UUID) -> ModelT | None:
        return self.db.get(self.model, record_id)

    def add(self, instance: ModelT) -> ModelT:
        self.db.add(instance)
        self.db.flush()
        return instance

    def delete(self, instance: ModelT) -> None:
        self.db.delete(instance)
        self.db.flush()

    def count_all(self) -> int:
        stmt = select(func.count()).select_from(self.model)
        return int(self.db.execute(stmt).scalar_one())

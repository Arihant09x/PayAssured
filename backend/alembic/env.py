"""Alembic migration environment configured for PayAssured IT Asset Manager."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from app.core.config import get_settings
from app.core.database import resolve_sqlalchemy_engine_config
from app.models import Base  # noqa: F401 - ensures all models are registered

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def get_database_url_and_args() -> tuple[str, dict]:
    """Resolve direct migration URL if provided, else standard pooled URL."""
    return resolve_sqlalchemy_engine_config(get_settings().migration_database_url)


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url, _ = get_database_url_and_args()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    url, connect_args = get_database_url_and_args()
    connectable = create_engine(
        url,
        connect_args=connect_args,
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

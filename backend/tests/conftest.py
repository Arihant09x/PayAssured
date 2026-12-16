"""Isolated Pytest fixtures using schema_translate_map (or TEST_DATABASE_URL) safely."""

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, pool, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import Base, get_db, resolve_sqlalchemy_engine_config
from app.core.permissions import UserRole
from app.core.security import hash_password
from app.main import app
from app.models import OrganizationSetting, User

TEST_SCHEMA = "test_payassured"


@pytest.fixture(scope="session")
def test_engine():
    """Provision an isolated schema using SQLAlchemy schema_translate_map (pooler-safe)."""
    settings = get_settings()
    raw_url = settings.test_database_url or settings.database_url
    url, connect_args = resolve_sqlalchemy_engine_config(raw_url)
    base_engine = create_engine(
        url,
        connect_args=connect_args,
        poolclass=pool.NullPool,
        future=True,
    )

    using_isolated_schema = not settings.test_database_url
    if using_isolated_schema:
        with base_engine.begin() as conn:
            conn.execute(text(f"DROP SCHEMA IF EXISTS {TEST_SCHEMA} CASCADE"))
            conn.execute(text(f"CREATE SCHEMA {TEST_SCHEMA}"))
        scoped_engine = base_engine.execution_options(schema_translate_map={None: TEST_SCHEMA})
    else:
        scoped_engine = base_engine

    with scoped_engine.begin() as conn:
        Base.metadata.create_all(bind=conn)

    try:
        yield scoped_engine
    finally:
        if using_isolated_schema:
            with base_engine.begin() as conn:
                conn.execute(text(f"DROP SCHEMA IF EXISTS {TEST_SCHEMA} CASCADE"))
        else:
            with scoped_engine.begin() as conn:
                Base.metadata.drop_all(bind=conn)
        base_engine.dispose()


@pytest.fixture
def db_session(test_engine) -> Generator[Session, None, None]:
    """Run each test inside a rolled-back transaction in the isolated test schema."""
    connection = test_engine.connect()
    outer_tx = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        outer_tx.rollback()
        connection.close()


@pytest.fixture
def seeded_users(db_session: Session) -> dict[str, dict[str, str]]:
    """Provision isolated Admin, Manager, and Viewer test users and default settings."""
    users = {
        "admin": ("Admin Tester", "admin.test@payassured.example", "AdminPass!123", UserRole.ADMIN),
        "manager": ("Manager Tester", "manager.test@payassured.example", "ManagerPass!123", UserRole.MANAGER),
        "viewer": ("Viewer Tester", "viewer.test@payassured.example", "ViewerPass!123", UserRole.VIEWER),
    }
    for _, (name, email, pwd, role) in users.items():
        db_session.add(
            User(
                full_name=name,
                email=email,
                hashed_password=hash_password(pwd),
                role=role,
                is_active=True,
            )
        )
    db_session.add(OrganizationSetting())
    db_session.flush()
    return {
        key: {"email": email, "password": pwd}
        for key, (_, email, pwd, _) in users.items()
    }


@pytest.fixture
def client(db_session: Session, seeded_users: dict[str, dict[str, str]]) -> Generator[TestClient, None, None]:
    """FastAPI TestClient wired to the isolated, rolled-back test session."""
    _ = seeded_users

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def login_headers(client: TestClient, creds: dict[str, str]) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json=creds)
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    return {"Authorization": f"Bearer {body['data']['access_token']}"}

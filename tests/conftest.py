import os
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

os.environ.setdefault(
    "SECRET_KEY",
    "test-secret-key-for-pytest-suite-must-be-at-least-32-characters-long",
)
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_forge_api.db")
os.environ.setdefault("RATE_LIMIT_AUTH", "1000/minute")
os.environ.setdefault("RATE_LIMIT_DEFAULT", "1000/minute")

from forge_api.config import get_settings  # noqa: E402
from forge_api.database import Base, SessionLocal, engine, get_db  # noqa: E402
from forge_api.main import create_app  # noqa: E402


@pytest.fixture(autouse=True)
def reset_database() -> Generator[None, None, None]:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(db_session: Session) -> Generator[TestClient, None, None]:
    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    get_settings.cache_clear()


from tests.helpers import login_user, register_user


@pytest.fixture
def auth_headers(client: TestClient) -> dict[str, str]:
    register_user(client, "owner@example.com")
    token = login_user(client, "owner@example.com")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def other_user_headers(client: TestClient) -> dict[str, str]:
    register_user(client, "intruder@example.com", password="Intruder1")
    token = login_user(client, "intruder@example.com", password="Intruder1")
    return {"Authorization": f"Bearer {token}"}

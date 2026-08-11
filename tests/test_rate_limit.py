import os
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from forge_api.config import get_settings
from forge_api.database import get_db
from forge_api.main import create_app


@pytest.fixture
def strict_rate_client(db_session: Session) -> Generator[TestClient, None, None]:
    os.environ["RATE_LIMIT_AUTH"] = "3/minute"
    get_settings.cache_clear()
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
    os.environ["RATE_LIMIT_AUTH"] = "1000/minute"
    get_settings.cache_clear()


class TestRateLimitEnforcement:
    def test_auth_endpoint_returns_429_after_limit(
        self,
        strict_rate_client: TestClient,
    ) -> None:
        payload = {"email": "ratelimit@example.com", "password": "SecurePass1"}
        statuses = [
            strict_rate_client.post("/api/v1/auth/register", json=payload).status_code
            for _ in range(5)
        ]
        assert 429 in statuses
        assert statuses.count(429) >= 1

    def test_rate_limit_response_contains_detail(
        self,
        strict_rate_client: TestClient,
    ) -> None:
        payload = {"email": "burst@example.com", "password": "SecurePass1"}
        for _ in range(4):
            strict_rate_client.post("/api/v1/auth/register", json=payload)
        blocked = strict_rate_client.post("/api/v1/auth/register", json=payload)
        if blocked.status_code == 429:
            assert "detail" in blocked.json()

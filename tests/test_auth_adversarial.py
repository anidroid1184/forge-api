from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from jose import jwt
from tests.helpers import login_user, register_user

from forge_api.config import get_settings


class TestAuthAdversarial:
    def test_register_rejects_weak_numeric_password(self, client: TestClient) -> None:
        response = client.post(
            "/api/v1/auth/register",
            json={"email": "weak@example.com", "password": "12345678"},
        )
        assert response.status_code == 422
        assert "numeric" in response.text.lower()

    def test_register_rejects_password_without_mixed_case(self, client: TestClient) -> None:
        response = client.post(
            "/api/v1/auth/register",
            json={"email": "weak@example.com", "password": "alllowercase1"},
        )
        assert response.status_code == 422

    def test_login_with_nonexistent_user_returns_401_not_404(self, client: TestClient) -> None:
        response = client.post(
            "/api/v1/auth/login",
            json={"email": "ghost@example.com", "password": "SecurePass1"},
        )
        assert response.status_code == 401
        assert response.json()["detail"] == "Incorrect email or password"

    def test_protected_route_without_token_returns_401(self, client: TestClient) -> None:
        response = client.get("/api/v1/notes")
        assert response.status_code == 401
        assert response.headers.get("www-authenticate") == "Bearer"

    def test_protected_route_with_malformed_authorization_header(self, client: TestClient) -> None:
        response = client.get(
            "/api/v1/notes",
            headers={"Authorization": "Token not-a-jwt"},
        )
        assert response.status_code == 401

    def test_protected_route_with_tampered_jwt_signature(self, client: TestClient) -> None:
        register_user(client, "tamper@example.com")
        token = login_user(client, "tamper@example.com")
        parts = token.split(".")
        tampered = f"{parts[0]}.{parts[1]}.invalidsignature"
        response = client.get(
            "/api/v1/notes",
            headers={"Authorization": f"Bearer {tampered}"},
        )
        assert response.status_code == 401

    def test_protected_route_with_expired_jwt(self, client: TestClient) -> None:
        settings = get_settings()
        expired = jwt.encode(
            {
                "sub": "expired@example.com",
                "exp": int((datetime.now(UTC) - timedelta(minutes=5)).timestamp()),
            },
            settings.secret_key,
            algorithm=settings.jwt_algorithm,
        )
        response = client.get(
            "/api/v1/notes",
            headers={"Authorization": f"Bearer {expired}"},
        )
        assert response.status_code == 401

    def test_protected_route_with_jwt_missing_subject(self, client: TestClient) -> None:
        settings = get_settings()
        token = jwt.encode(
            {"exp": int((datetime.now(UTC) + timedelta(minutes=5)).timestamp())},
            settings.secret_key,
            algorithm=settings.jwt_algorithm,
        )
        response = client.get(
            "/api/v1/notes",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 401

    def test_protected_route_with_jwt_signed_by_wrong_secret(self, client: TestClient) -> None:
        token = jwt.encode(
            {
                "sub": "owner@example.com",
                "exp": int((datetime.now(UTC) + timedelta(minutes=5)).timestamp()),
            },
            "wrong-secret-key-that-is-still-long-enough-here",
            algorithm="HS256",
        )
        response = client.get(
            "/api/v1/notes",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 401

    def test_protected_route_with_valid_jwt_for_deleted_user(self, client: TestClient) -> None:
        register_user(client, "deleted@example.com")
        token = login_user(client, "deleted@example.com")
        # Forged token for a user that does not exist in the database
        settings = get_settings()
        orphan_token = jwt.encode(
            {
                "sub": "never-existed@example.com",
                "exp": int((datetime.now(UTC) + timedelta(minutes=5)).timestamp()),
            },
            settings.secret_key,
            algorithm=settings.jwt_algorithm,
        )
        response = client.get(
            "/api/v1/notes",
            headers={"Authorization": f"Bearer {orphan_token}"},
        )
        assert response.status_code == 401
        assert response.json()["detail"] == "User not found"

        # Original token still works for existing user
        ok = client.get("/api/v1/notes", headers={"Authorization": f"Bearer {token}"})
        assert ok.status_code == 200

    def test_sql_injection_strings_in_login_do_not_bypass_auth(self, client: TestClient) -> None:
        register_user(client, "real@example.com")
        payloads = [
            {"email": "real@example.com' OR '1'='1", "password": "SecurePass1"},
            {"email": "admin'--", "password": "SecurePass1"},
            {"email": "real@example.com", "password": "' OR '1'='1"},
        ]
        for payload in payloads:
            response = client.post("/api/v1/auth/login", json=payload)
            assert response.status_code in {401, 422}

    def test_duplicate_registration_returns_409(self, client: TestClient) -> None:
        register_user(client, "dup@example.com")
        response = client.post(
            "/api/v1/auth/register",
            json={"email": "dup@example.com", "password": "SecurePass1"},
        )
        assert response.status_code == 409

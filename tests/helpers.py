"""Test helpers shared across adversarial test modules."""

from fastapi.testclient import TestClient


def register_user(client: TestClient, email: str, password: str = "SecurePass1") -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password},
    )
    assert response.status_code == 201
    return response.json()


def login_user(client: TestClient, email: str, password: str = "SecurePass1") -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    return response.json()["access_token"]

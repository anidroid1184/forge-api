from fastapi.testclient import TestClient
from tests.helpers import login_user, register_user


class TestHealthAndOpenAPI:
    def test_health_endpoint_is_public(self, client: TestClient) -> None:
        response = client.get("/health")
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "ok"
        assert body["service"] == "forge-api"
        assert "timestamp" in body

    def test_openapi_schema_available(self, client: TestClient) -> None:
        response = client.get("/openapi.json")
        assert response.status_code == 200
        schema = response.json()
        assert schema["info"]["title"] == "Forge API"
        assert "/api/v1/auth/login" in schema["paths"]

    def test_happy_path_note_crud(self, client: TestClient) -> None:
        register_user(client, "happy@example.com")
        token = login_user(client, "happy@example.com")
        headers = {"Authorization": f"Bearer {token}"}

        create = client.post(
            "/api/v1/notes",
            headers=headers,
            json={"title": "Demo", "content": "Hello forge"},
        )
        assert create.status_code == 201
        note_id = create.json()["id"]

        listed = client.get("/api/v1/notes", headers=headers)
        assert len(listed.json()) == 1

        updated = client.patch(
            f"/api/v1/notes/{note_id}",
            headers=headers,
            json={"content": "Updated"},
        )
        assert updated.json()["content"] == "Updated"

        deleted = client.delete(f"/api/v1/notes/{note_id}", headers=headers)
        assert deleted.status_code == 204

        missing = client.get(f"/api/v1/notes/{note_id}", headers=headers)
        assert missing.status_code == 404

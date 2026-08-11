from fastapi.testclient import TestClient


class TestValidationAdversarial:
    def test_oversized_title_rejected(
        self, client: TestClient, auth_headers: dict[str, str]
    ) -> None:
        response = client.post(
            "/api/v1/notes",
            headers=auth_headers,
            json={"title": "x" * 201, "content": "ok"},
        )
        assert response.status_code == 422

    def test_oversized_content_rejected(
        self, client: TestClient, auth_headers: dict[str, str]
    ) -> None:
        response = client.post(
            "/api/v1/notes",
            headers=auth_headers,
            json={"title": "ok", "content": "c" * 10_001},
        )
        assert response.status_code == 422

    def test_blank_title_after_strip_rejected(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
    ) -> None:
        response = client.post(
            "/api/v1/notes",
            headers=auth_headers,
            json={"title": "   ", "content": "ok"},
        )
        assert response.status_code == 422

    def test_invalid_email_on_register(self, client: TestClient) -> None:
        response = client.post(
            "/api/v1/auth/register",
            json={"email": "not-an-email", "password": "SecurePass1"},
        )
        assert response.status_code == 422

    def test_xss_payload_stored_as_plain_text_not_executed(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
    ) -> None:
        payload = "<script>alert('xss')</script>"
        create = client.post(
            "/api/v1/notes",
            headers=auth_headers,
            json={"title": "xss", "content": payload},
        )
        assert create.status_code == 201
        note_id = create.json()["id"]
        fetched = client.get(f"/api/v1/notes/{note_id}", headers=auth_headers)
        assert fetched.json()["content"] == payload

    def test_null_byte_injection_in_title(
        self, client: TestClient, auth_headers: dict[str, str]
    ) -> None:
        response = client.post(
            "/api/v1/notes",
            headers=auth_headers,
            json={"title": "valid\x00hidden", "content": "body"},
        )
        assert response.status_code == 422

    def test_unicode_homoglyph_email_normalized_on_register(self, client: TestClient) -> None:
        response = client.post(
            "/api/v1/auth/register",
            json={"email": "User@Example.com", "password": "SecurePass1"},
        )
        assert response.status_code == 201
        duplicate = client.post(
            "/api/v1/auth/register",
            json={"email": "user@example.com", "password": "SecurePass2"},
        )
        assert duplicate.status_code == 409

    def test_patch_with_empty_title_rejected(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
    ) -> None:
        create = client.post(
            "/api/v1/notes",
            headers=auth_headers,
            json={"title": "Original", "content": "body"},
        )
        note_id = create.json()["id"]
        response = client.patch(
            f"/api/v1/notes/{note_id}",
            headers=auth_headers,
            json={"title": "   "},
        )
        assert response.status_code == 422

    def test_extra_fields_rejected_on_strict_models(self, client: TestClient) -> None:
        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": "extra@example.com",
                "password": "SecurePass1",
                "is_admin": True,
            },
        )
        assert response.status_code == 422

    def test_negative_note_id_handled_safely(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
    ) -> None:
        response = client.get("/api/v1/notes/-1", headers=auth_headers)
        assert response.status_code == 404

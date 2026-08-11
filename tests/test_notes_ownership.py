from fastapi.testclient import TestClient


class TestNotesOwnershipAdversarial:
    def _create_note(
        self, client: TestClient, headers: dict[str, str], title: str = "Secret"
    ) -> int:
        response = client.post(
            "/api/v1/notes",
            headers=headers,
            json={"title": title, "content": "classified payload"},
        )
        assert response.status_code == 201
        return response.json()["id"]

    def test_user_cannot_read_other_users_note(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
        other_user_headers: dict[str, str],
    ) -> None:
        note_id = self._create_note(client, auth_headers)
        response = client.get(f"/api/v1/notes/{note_id}", headers=other_user_headers)
        assert response.status_code == 404

    def test_user_cannot_update_other_users_note(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
        other_user_headers: dict[str, str],
    ) -> None:
        note_id = self._create_note(client, auth_headers)
        response = client.patch(
            f"/api/v1/notes/{note_id}",
            headers=other_user_headers,
            json={"title": "Hijacked"},
        )
        assert response.status_code == 404

        owner_view = client.get(f"/api/v1/notes/{note_id}", headers=auth_headers)
        assert owner_view.json()["title"] == "Secret"

    def test_user_cannot_delete_other_users_note(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
        other_user_headers: dict[str, str],
    ) -> None:
        note_id = self._create_note(client, auth_headers)
        response = client.delete(f"/api/v1/notes/{note_id}", headers=other_user_headers)
        assert response.status_code == 404

        owner_view = client.get(f"/api/v1/notes/{note_id}", headers=auth_headers)
        assert owner_view.status_code == 200

    def test_list_notes_never_leaks_other_users_data(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
        other_user_headers: dict[str, str],
    ) -> None:
        self._create_note(client, auth_headers, title="Owner only")
        self._create_note(client, other_user_headers, title="Intruder only")

        owner_list = client.get("/api/v1/notes", headers=auth_headers)
        intruder_list = client.get("/api/v1/notes", headers=other_user_headers)

        owner_titles = {note["title"] for note in owner_list.json()}
        intruder_titles = {note["title"] for note in intruder_list.json()}

        assert owner_titles == {"Owner only"}
        assert intruder_titles == {"Intruder only"}

    def test_id_enumeration_returns_404_not_403(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
        other_user_headers: dict[str, str],
    ) -> None:
        note_id = self._create_note(client, auth_headers)
        response = client.get(f"/api/v1/notes/{note_id}", headers=other_user_headers)
        assert response.status_code == 404
        assert "403" not in str(response.status_code)

    def test_unauthenticated_crud_is_rejected(self, client: TestClient) -> None:
        endpoints = [
            ("get", "/api/v1/notes"),
            ("post", "/api/v1/notes"),
            ("get", "/api/v1/notes/1"),
            ("patch", "/api/v1/notes/1"),
            ("delete", "/api/v1/notes/1"),
        ]
        for method, path in endpoints:
            kwargs: dict[str, object] = {}
            if method in {"post", "patch"}:
                kwargs["json"] = {"title": "x", "content": "y"}
            response = getattr(client, method)(path, **kwargs)
            assert response.status_code == 401

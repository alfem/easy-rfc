"""Pruebas de integración de la API."""

from .conftest import auth_header


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_login_and_me(client):
    headers = auth_header(client, "admin", "admin")
    resp = client.get("/auth/me", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["username"] == "admin"
    assert resp.json()["is_admin"] is True


def test_create_user_and_login(client):
    admin = auth_header(client, "admin", "admin")
    resp = client.post(
        "/users",
        json={"username": "alice", "email": "alice@example.com", "password": "secret"},
        headers=admin,
    )
    assert resp.status_code == 201
    assert resp.json()["username"] == "alice"
    # alice puede autenticarse
    assert "Authorization" in auth_header(client, "alice", "secret")


def test_non_admin_cannot_create_user(client):
    admin = auth_header(client, "admin", "admin")
    client.post(
        "/users",
        json={"username": "bob", "email": "b@example.com", "password": "secret"},
        headers=admin,
    )
    bob = auth_header(client, "bob", "secret")
    resp = client.post(
        "/users",
        json={"username": "eve", "email": "e@example.com", "password": "secret"},
        headers=bob,
    )
    assert resp.status_code == 403


def test_document_and_comments_flow(client):
    admin = auth_header(client, "admin", "admin")

    # Subir un documento markdown
    resp = client.post(
        "/documents/upload",
        data={"title": "Ejemplo"},
        files={"file": ("ejemplo.md", b"# Titulo\n\nParrafo de prueba.", "text/markdown")},
        headers=admin,
    )
    assert resp.status_code == 201
    doc = resp.json()
    assert doc["content"] == "# Titulo\n\nParrafo de prueba."

    # Listar documentos
    resp = client.get("/documents", headers=admin)
    assert resp.status_code == 200
    assert len(resp.json()) == 1

    # Comentario general
    resp = client.post(
        f"/documents/{doc['id']}/comments",
        json={"body": "Comentario general"},
        headers=admin,
    )
    assert resp.status_code == 201
    assert resp.json()["anchor_start"] is None
    assert resp.json()["author_username"] == "admin"

    # Comentario anclado
    resp = client.post(
        f"/documents/{doc['id']}/comments",
        json={"body": "Comentario anclado", "anchor_start": 2, "anchor_end": 8, "anchor_text": "Titulo"},
        headers=admin,
    )
    assert resp.status_code == 201
    anchored_id = resp.json()["id"]
    assert resp.json()["anchor_text"] == "Titulo"

    # Respuesta encadenada
    resp = client.post(
        f"/comments/{anchored_id}/reply",
        json={"body": "Respuesta"},
        headers=admin,
    )
    assert resp.status_code == 201
    assert resp.json()["parent_id"] == anchored_id

    # Listar comentarios
    resp = client.get(f"/documents/{doc['id']}/comments", headers=admin)
    assert resp.status_code == 200
    assert len(resp.json()) == 3

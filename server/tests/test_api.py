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


def test_download_document(client):
    admin = auth_header(client, "admin", "admin")
    resp = client.post(
        "/documents/upload",
        data={"title": "guia.md"},
        files={"file": ("guia.md", b"# Guia\n\n- item1\n- item2", "text/markdown")},
        headers=admin,
    )
    doc = resp.json()

    resp = client.get(f"/documents/{doc['id']}/download", headers=admin)
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/markdown")
    assert "attachment" in resp.headers["content-disposition"]
    assert "guia.md" in resp.headers["content-disposition"]
    assert resp.content == b"# Guia\n\n- item1\n- item2"


def test_document_report(client):
    admin = auth_header(client, "admin", "admin")
    resp = client.post(
        "/documents/upload",
        data={"title": "informe"},
        files={"file": ("informe.md", b"# Titulo\n\nTexto.\n\n- a\n- b", "text/markdown")},
        headers=admin,
    )
    doc = resp.json()
    client.post(
        f"/documents/{doc['id']}/comments",
        json={"body": "comentario", "anchor_start": 2, "anchor_end": 8, "anchor_text": "Titulo"},
        headers=admin,
    )
    client.post(f"/documents/{doc['id']}/comments", json={"body": "general"}, headers=admin)

    resp = client.get(f"/documents/{doc['id']}/report", headers=admin)
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.content.startswith(b"%PDF")
    full_len = len(resp.content)
    assert full_len > 500

    # sin comentarios: PDF válido y más pequeño que el completo
    resp = client.get(f"/documents/{doc['id']}/report?include_comments=false", headers=admin)
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.content.startswith(b"%PDF")
    assert len(resp.content) < full_len


def test_ldap_settings(client):
    admin = auth_header(client, "admin", "admin")
    resp = client.get("/ldap/settings", headers=admin)
    assert resp.status_code == 200
    assert resp.json()["ldap.enabled"] == "false"
    assert resp.json()["ldap.bind_password"] == ""

    resp = client.put(
        "/ldap/settings",
        json={"ldap.enabled": "true", "ldap.server": "ldap://ldap.example.com"},
        headers=admin,
    )
    assert resp.status_code == 200
    assert resp.json()["ldap.enabled"] == "true"
    assert resp.json()["ldap.server"] == "ldap://ldap.example.com"

    # se desactiva para no afectar al resto de tests
    client.put("/ldap/settings", json={"ldap.enabled": "false"}, headers=admin)


def test_ldap_only_registered_users(client, monkeypatch):
    from app import ldap as ldap_module

    admin = auth_header(client, "admin", "admin")

    # Dar de alta un usuario LDAP (sin contraseña local)
    resp = client.post(
        "/users",
        json={"username": "ldapuser", "email": "", "password": "", "source": "ldap"},
        headers=admin,
    )
    assert resp.status_code == 201
    assert resp.json()["source"] == "ldap"

    # Activar LDAP y simular que la autenticación LDAP siempre tiene éxito
    client.put("/ldap/settings", json={"ldap.enabled": "true"}, headers=admin)
    monkeypatch.setattr(ldap_module, "authenticate_ldap", lambda *a, **k: True)

    # El usuario LDAP dado de alta puede entrar
    resp = client.post("/auth/token", data={"username": "ldapuser", "password": "x"})
    assert resp.status_code == 200

    # Un usuario NO dado de alta no puede entrar (no hay auto-provisión)
    resp = client.post("/auth/token", data={"username": "desconocido", "password": "x"})
    assert resp.status_code == 400

    # desactivar LDAP
    client.put("/ldap/settings", json={"ldap.enabled": "false"}, headers=admin)


def test_document_visibility_by_group(client):
    admin = auth_header(client, "admin", "admin")

    # Documento sin asignar
    resp = client.post(
        "/documents/upload",
        data={"title": "doc-no-asignado"},
        files={"file": ("d.md", b"# Doc\n\ntexto", "text/markdown")},
        headers=admin,
    )
    doc = resp.json()

    # Usuario sin grupos
    resp = client.post(
        "/users",
        json={"username": "pepe", "email": "", "password": "secreto"},
        headers=admin,
    )
    pepe_id = resp.json()["id"]
    pepe = auth_header(client, "pepe", "secreto")

    # Sin grupos no ve ningún documento (ni los no asignados)
    resp = client.get("/documents", headers=pepe)
    assert resp.status_code == 200
    assert resp.json() == []

    # Y no puede acceder al documento no asignado
    resp = client.get(f"/documents/{doc['id']}", headers=pepe)
    assert resp.status_code == 403

    # Asignar a pepe a un grupo y el documento a ese grupo
    resp = client.post("/groups", json={"name": "grupo1"}, headers=admin)
    gid = resp.json()["id"]
    client.put(f"/groups/{gid}/members", json={"member_ids": [pepe_id]}, headers=admin)
    client.post(f"/documents/{doc['id']}/assign", json={"group_id": gid}, headers=admin)

    # Ahora pepe ve solo ese documento
    resp = client.get("/documents", headers=pepe)
    assert resp.status_code == 200
    assert [d["id"] for d in resp.json()] == [doc["id"]]


def test_document_assign_deadline(client):
    admin = auth_header(client, "admin", "admin")
    resp = client.post(
        "/documents/upload",
        data={"title": "doc-deadline"},
        files={"file": ("d.md", b"# h", "text/markdown")},
        headers=admin,
    )
    doc = resp.json()

    # Asignar fecha de cierre en formato naive (sin zona horaria)
    resp = client.post(
        f"/documents/{doc['id']}/assign",
        json={"group_id": None, "deadline": "2026-09-01T15:00"},
        headers=admin,
    )
    assert resp.status_code == 200
    assert resp.json()["deadline"] is not None

    # Leer de vuelta: la fecha/hora debe mantenerse sin descuadre
    resp = client.get(f"/documents/{doc['id']}", headers=admin)
    deadline = resp.json()["deadline"]
    assert deadline is not None
    assert deadline.startswith("2026-09-01T15:00")


def test_document_close_reopen(client):
    admin = auth_header(client, "admin", "admin")
    resp = client.post(
        "/documents/upload",
        data={"title": "doc-cerrar"},
        files={"file": ("d.md", b"# h", "text/markdown")},
        headers=admin,
    )
    doc = resp.json()

    # cerrar
    resp = client.post(f"/documents/{doc['id']}/close", headers=admin)
    assert resp.status_code == 200
    assert resp.json()["debate_closed"] is True

    # reabrir
    resp = client.post(f"/documents/{doc['id']}/reopen", headers=admin)
    assert resp.status_code == 200
    assert resp.json()["debate_closed"] is False

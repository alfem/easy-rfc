"""API integration tests."""

from .conftest import auth_header


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_login_and_me(client):
    headers = auth_header(client, "admin", "admin")
    resp = client.get("/api/auth/me", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["username"] == "admin"
    assert resp.json()["is_admin"] is True


def test_create_user_and_login(client):
    admin = auth_header(client, "admin", "admin")
    resp = client.post(
        "/api/users",
        json={"username": "alice", "email": "alice@example.com", "password": "secret"},
        headers=admin,
    )
    assert resp.status_code == 201
    assert resp.json()["username"] == "alice"
    # alice can authenticate
    assert "Authorization" in auth_header(client, "alice", "secret")


def test_non_admin_cannot_create_user(client):
    admin = auth_header(client, "admin", "admin")
    client.post(
        "/api/users",
        json={"username": "bob", "email": "b@example.com", "password": "secret"},
        headers=admin,
    )
    bob = auth_header(client, "bob", "secret")
    resp = client.post(
        "/api/users",
        json={"username": "eve", "email": "e@example.com", "password": "secret"},
        headers=bob,
    )
    assert resp.status_code == 403


def test_document_and_comments_flow(client):
    admin = auth_header(client, "admin", "admin")

    # Upload a markdown document
    resp = client.post(
        "/api/documents/upload",
        data={"title": "Example"},
        files={"file": ("example.md", b"# Title\n\nTest paragraph.", "text/markdown")},
        headers=admin,
    )
    assert resp.status_code == 201
    doc = resp.json()
    assert doc["content"] == "# Title\n\nTest paragraph."

    # List documents
    resp = client.get("/api/documents", headers=admin)
    assert resp.status_code == 200
    assert len(resp.json()) == 1

    # General comment
    resp = client.post(
        f"/api/documents/{doc['id']}/comments",
        json={"body": "General comment"},
        headers=admin,
    )
    assert resp.status_code == 201
    assert resp.json()["link_start"] is None
    assert resp.json()["author_username"] == "admin"

    # Linked comment
    resp = client.post(
        f"/api/documents/{doc['id']}/comments",
        json={"body": "Linked comment", "link_start": 2, "link_end": 7, "link_text": "Title"},
        headers=admin,
    )
    assert resp.status_code == 201
    linked_id = resp.json()["id"]
    assert resp.json()["link_text"] == "Title"

    # Threaded reply
    resp = client.post(
        f"/api/comments/{linked_id}/reply",
        json={"body": "Reply"},
        headers=admin,
    )
    assert resp.status_code == 201
    assert resp.json()["parent_id"] == linked_id

    # List comments
    resp = client.get(f"/api/documents/{doc['id']}/comments", headers=admin)
    assert resp.status_code == 200
    assert len(resp.json()) == 3


def test_download_document(client):
    admin = auth_header(client, "admin", "admin")
    resp = client.post(
        "/api/documents/upload",
        data={"title": "guide.md"},
        files={"file": ("guide.md", b"# Guide\n\n- item1\n- item2", "text/markdown")},
        headers=admin,
    )
    doc = resp.json()

    resp = client.get(f"/api/documents/{doc['id']}/download", headers=admin)
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/markdown")
    assert "attachment" in resp.headers["content-disposition"]
    assert "guide.md" in resp.headers["content-disposition"]
    assert resp.content == b"# Guide\n\n- item1\n- item2"


def test_document_report(client):
    admin = auth_header(client, "admin", "admin")
    resp = client.post(
        "/api/documents/upload",
        data={"title": "report"},
        files={"file": ("report.md", b"# Title\n\nText.\n\n- a\n- b", "text/markdown")},
        headers=admin,
    )
    doc = resp.json()
    client.post(
        f"/api/documents/{doc['id']}/comments",
        json={"body": "comment", "link_start": 2, "link_end": 7, "link_text": "Title"},
        headers=admin,
    )
    client.post(f"/api/documents/{doc['id']}/comments", json={"body": "general"}, headers=admin)

    resp = client.get(f"/api/documents/{doc['id']}/report", headers=admin)
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.content.startswith(b"%PDF")
    full_len = len(resp.content)
    assert full_len > 500

    # without comments: valid PDF and smaller than the full one
    resp = client.get(f"/api/documents/{doc['id']}/report?include_comments=false", headers=admin)
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.content.startswith(b"%PDF")
    assert len(resp.content) < full_len


def test_ldap_settings(client):
    admin = auth_header(client, "admin", "admin")
    resp = client.get("/api/ldap/settings", headers=admin)
    assert resp.status_code == 200
    assert resp.json()["ldap.enabled"] == "false"
    assert resp.json()["ldap.bind_password"] == ""

    resp = client.put(
        "/api/ldap/settings",
        json={"ldap.enabled": "true", "ldap.server": "ldap://ldap.example.com"},
        headers=admin,
    )
    assert resp.status_code == 200
    assert resp.json()["ldap.enabled"] == "true"
    assert resp.json()["ldap.server"] == "ldap://ldap.example.com"

    # disable so it doesn't affect the other tests
    client.put("/api/ldap/settings", json={"ldap.enabled": "false"}, headers=admin)


def test_ldap_only_registered_users(client, monkeypatch):
    from app import ldap as ldap_module

    admin = auth_header(client, "admin", "admin")

    # Register an LDAP user (no local password)
    resp = client.post(
        "/api/users",
        json={"username": "ldapuser", "email": "", "password": "", "source": "ldap"},
        headers=admin,
    )
    assert resp.status_code == 201
    assert resp.json()["source"] == "ldap"

    # Enable LDAP and simulate always-successful LDAP authentication
    client.put("/api/ldap/settings", json={"ldap.enabled": "true"}, headers=admin)
    monkeypatch.setattr(ldap_module, "authenticate_ldap", lambda *a, **k: True)

    # The registered LDAP user can sign in
    resp = client.post("/api/auth/token", data={"username": "ldapuser", "password": "x"})
    assert resp.status_code == 200

    # An unregistered user cannot sign in (no auto-provisioning)
    resp = client.post("/api/auth/token", data={"username": "unknown", "password": "x"})
    assert resp.status_code == 400

    # disable LDAP
    client.put("/api/ldap/settings", json={"ldap.enabled": "false"}, headers=admin)


def test_document_visibility_by_group(client):
    admin = auth_header(client, "admin", "admin")

    # Unassigned document
    resp = client.post(
        "/api/documents/upload",
        data={"title": "doc-unassigned"},
        files={"file": ("d.md", b"# Doc\n\ntext", "text/markdown")},
        headers=admin,
    )
    doc = resp.json()

    # User with no groups
    resp = client.post(
        "/api/users",
        json={"username": "pepe", "email": "", "password": "secret"},
        headers=admin,
    )
    pepe_id = resp.json()["id"]
    pepe = auth_header(client, "pepe", "secret")

    # With no groups they see no documents (not even unassigned ones)
    resp = client.get("/api/documents", headers=pepe)
    assert resp.status_code == 200
    assert resp.json() == []

    # And cannot access the unassigned document
    resp = client.get(f"/api/documents/{doc['id']}", headers=pepe)
    assert resp.status_code == 403

    # Assign pepe to a group and the document to that group
    resp = client.post("/api/groups", json={"name": "group1"}, headers=admin)
    gid = resp.json()["id"]
    client.put(f"/api/groups/{gid}/members", json={"member_ids": [pepe_id]}, headers=admin)
    client.post(f"/api/documents/{doc['id']}/assign", json={"group_id": gid}, headers=admin)

    # Now pepe sees only that document
    resp = client.get("/api/documents", headers=pepe)
    assert resp.status_code == 200
    assert [d["id"] for d in resp.json()] == [doc["id"]]


def test_document_assign_deadline(client):
    admin = auth_header(client, "admin", "admin")
    resp = client.post(
        "/api/documents/upload",
        data={"title": "doc-deadline"},
        files={"file": ("d.md", b"# h", "text/markdown")},
        headers=admin,
    )
    doc = resp.json()

    # Assign a deadline in naive format (no timezone)
    resp = client.post(
        f"/api/documents/{doc['id']}/assign",
        json={"group_id": None, "deadline": "2026-09-01T15:00"},
        headers=admin,
    )
    assert resp.status_code == 200
    assert resp.json()["deadline"] is not None

    # Read back: the date/time must be preserved without shifting
    resp = client.get(f"/api/documents/{doc['id']}", headers=admin)
    deadline = resp.json()["deadline"]
    assert deadline is not None
    assert deadline.startswith("2026-09-01T15:00")


def test_document_close_reopen(client):
    admin = auth_header(client, "admin", "admin")
    resp = client.post(
        "/api/documents/upload",
        data={"title": "doc-close"},
        files={"file": ("d.md", b"# h", "text/markdown")},
        headers=admin,
    )
    doc = resp.json()

    # close
    resp = client.post(f"/api/documents/{doc['id']}/close", headers=admin)
    assert resp.status_code == 200
    assert resp.json()["debate_closed"] is True

    # reopen
    resp = client.post(f"/api/documents/{doc['id']}/reopen", headers=admin)
    assert resp.status_code == 200
    assert resp.json()["debate_closed"] is False


def test_user_group_assignment(client):
    admin = auth_header(client, "admin", "admin")

    resp = client.post(
        "/api/users",
        json={"username": "carol", "email": "c@example.com", "password": "secret"},
        headers=admin,
    )
    carol_id = resp.json()["id"]
    g1 = client.post("/api/groups", json={"name": "g1"}, headers=admin).json()
    g2 = client.post("/api/groups", json={"name": "g2"}, headers=admin).json()

    # Assign carol to both groups from the user side
    resp = client.put(
        f"/api/users/{carol_id}/groups", json={"group_ids": [g1["id"], g2["id"]]}, headers=admin
    )
    assert resp.status_code == 200

    # The groups report carol as a member
    members = {
        g["id"]: [m["id"] for m in g["members"]]
        for g in client.get("/api/groups", headers=admin).json()
    }
    assert carol_id in members[g1["id"]]
    assert carol_id in members[g2["id"]]

    # Replacing the list keeps only g1
    client.put(f"/api/users/{carol_id}/groups", json={"group_ids": [g1["id"]]}, headers=admin)
    members = {
        g["id"]: [m["id"] for m in g["members"]]
        for g in client.get("/api/groups", headers=admin).json()
    }
    assert carol_id in members[g1["id"]]
    assert carol_id not in members[g2["id"]]

    # Unknown user
    resp = client.put("/api/users/999999/groups", json={"group_ids": []}, headers=admin)
    assert resp.status_code == 404


def test_document_activity_log(client):
    from app import models
    from app.db import SessionLocal

    admin = auth_header(client, "admin", "admin")
    admin_id = client.get("/api/auth/me", headers=admin).json()["id"]

    resp = client.post(
        "/api/documents/upload",
        data={"title": "activity"},
        files={"file": ("a.md", b"# A\n\ntext", "text/markdown")},
        headers=admin,
    )
    doc_id = resp.json()["id"]

    # Views: detail and download
    client.get(f"/api/documents/{doc_id}", headers=admin)
    client.get(f"/api/documents/{doc_id}/download", headers=admin)
    # Comment + reply
    c = client.post(
        f"/api/documents/{doc_id}/comments", json={"body": "hi"}, headers=admin
    ).json()
    client.post(f"/api/comments/{c['id']}/reply", json={"body": "reply"}, headers=admin)
    # A failed access must NOT be logged
    assert client.get("/api/documents/999999", headers=admin).status_code == 404

    with SessionLocal() as db:
        events = (
            db.query(models.DocumentEvent)
            .filter(models.DocumentEvent.document_id == doc_id)
            .order_by(models.DocumentEvent.created_at)
            .all()
        )
    assert [e.action for e in events] == ["view", "view", "comment", "comment"]
    assert all(e.user_id == admin_id for e in events)

    # The report still renders, with and without comments
    for qs in ("", "?include_comments=false"):
        resp = client.get(f"/api/documents/{doc_id}/report{qs}", headers=admin)
        assert resp.status_code == 200
        assert resp.content.startswith(b"%PDF")

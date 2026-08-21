"""Configura un entorno de base de datos aislado antes de importar la app."""

import os
import shutil

TEST_DATA_DIR = "./testdata"

# Aislar la base de datos de test del entorno de desarrollo.
shutil.rmtree(TEST_DATA_DIR, ignore_errors=True)
os.makedirs(TEST_DATA_DIR, exist_ok=True)
os.environ["EASYRFC_DATA_DIR"] = TEST_DATA_DIR
os.environ["EASYRFC_DATABASE_URL"] = f"sqlite:///{TEST_DATA_DIR}/test.db"
os.environ["EASYRFC_SECRET_KEY"] = "test-secret"
os.environ["EASYRFC_ADMIN_PASSWORD"] = "admin"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


def auth_header(client, username: str, password: str) -> dict:
    resp = client.post(
        "/auth/token", data={"username": username, "password": password}
    )
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}

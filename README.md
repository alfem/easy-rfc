# easy-rfc

Web portal for discussing and commenting on technical documentation in work groups.

See [`SPEC.md`](SPEC.md) for the full specification.

## Structure

```
server/   → Python API (FastAPI + SQLite)
web/      → Angular + Bootstrap frontend
```

## Server

```bash
cd server
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env        # adjust credentials if you want
.venv/bin/uvicorn app.main:app --reload
```

- Interactive documentation (OpenAPI): http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health
- The API is exposed under the `/api` prefix (e.g. `/api/auth/token`, `/api/documents`).
- On startup it creates the administrator user (default `admin` / `admin`).

### Tests

```bash
cd server
.venv/bin/python -m pytest
```

## Frontend

```bash
cd web
npm install
npm start                  # serves at http://localhost:4200
```

The frontend calls the API through a relative `/api` path. In development, `npm start`
proxies `/api` to `http://localhost:8000` (see `web/proxy.conf.json`).

## Deployment (OpenShift)

See [`deploy/README.md`](deploy/README.md) for the single-container OpenShift
deployment (Dockerfile + Kubernetes/OpenShift manifests).

## Features

- **Auth**: local (JWT) with an initial administrator, plus **LDAP** configurable from the administration (real binding with `ldap3`; only pre-registered LDAP users can sign in).
- **Documents**: `.md` upload, creation from a Git repository, list, detail and **download of the original `.md`**.
- **PDF report** of the commented document, including the list of participants in the debate.
- **Comments**: general, anchored to a text fragment (selection in the document) and threaded replies; bidirectional comment ↔ anchor highlighting.
- **Admin**: user management, groups (with members), source repositories, documents (assign to group + deadline, close/reopen the debate, delete) and LDAP configuration.
- **Document view**: rendered markdown, right-hand comments panel, zoomable text.

## Pending

- Git repository credentials are stored in the database in plain text (use a secret manager in production).
- LDAP is validated only against the configuration; test it with a real LDAP server.

"""FastAPI application entry point."""

import logging
import os

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s %(name)s: %(message)s",
)

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from . import models  # noqa: F401  (registers the models in Base.metadata)
from .config import settings
from .db import Base, engine
from .routers import auth, comments, documents, groups, ldap, repos, users
from .seed import seed_admin


def _migrate_anchor_to_link() -> None:
    """Renames legacy 'anchor_*' columns to 'link_*' (one-off dev migration)."""
    from sqlalchemy import inspect, text

    insp = inspect(engine)
    if "comments" not in insp.get_table_names():
        return
    existing = {c["name"] for c in insp.get_columns("comments")}
    renames = {
        "anchor_start": "link_start",
        "anchor_end": "link_end",
        "anchor_text": "link_text",
    }
    with engine.begin() as conn:
        for old, new in renames.items():
            if old in existing and new not in existing:
                conn.execute(text(f"ALTER TABLE comments RENAME COLUMN {old} TO {new}"))


Base.metadata.create_all(bind=engine)
_migrate_anchor_to_link()
seed_admin()

app = FastAPI(title="easy-rfc-server")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


app.include_router(auth.router)
app.include_router(users.router)
app.include_router(groups.router)
app.include_router(ldap.router)
app.include_router(repos.router)
app.include_router(documents.router)
app.include_router(comments.router)


# Serve the built frontend (SPA) when a static dir is configured.
_STATIC_DIR = settings.static_dir


@app.get("/{full_path:path}", include_in_schema=False)
def spa_fallback(full_path: str):
    if not _STATIC_DIR:
        raise HTTPException(status_code=404, detail="Not found")
    # Unknown /api/* paths should return 404, not the SPA.
    if full_path == "api" or full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Not found")
    file_path = os.path.join(_STATIC_DIR, full_path)
    if full_path and os.path.isfile(file_path):
        return FileResponse(file_path)
    index = os.path.join(_STATIC_DIR, "index.html")
    if os.path.isfile(index):
        return FileResponse(index)
    raise HTTPException(status_code=404, detail="Not found")

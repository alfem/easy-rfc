"""FastAPI application entry point."""

import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s %(name)s: %(message)s",
)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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

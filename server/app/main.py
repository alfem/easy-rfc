"""Punto de entrada de la aplicación FastAPI."""

import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s %(name)s: %(message)s",
)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models  # noqa: F401  (registra los modelos en Base.metadata)
from .config import settings
from .db import Base, engine
from .routers import auth, comments, documents, groups, ldap, repos, users
from .seed import seed_admin

Base.metadata.create_all(bind=engine)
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

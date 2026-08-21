"""Motor y sesión de SQLAlchemy (SQLite)."""

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings

# Garantiza que exista el directorio de datos antes de crear el motor.
os.makedirs(settings.data_dir, exist_ok=True)

engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    """Dependencia FastAPI que cede una sesión por petición."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

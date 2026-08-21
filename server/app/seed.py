"""Creación del usuario administrador inicial."""

from .auth import hash_password
from .config import settings
from .db import SessionLocal
from .models import User


def seed_admin() -> None:
    db = SessionLocal()
    try:
        exists = (
            db.query(User).filter(User.username == settings.admin_username).first()
            is not None
        )
        if not exists:
            db.add(
                User(
                    username=settings.admin_username,
                    email=settings.admin_email,
                    password_hash=hash_password(settings.admin_password),
                    is_admin=True,
                    source="local",
                )
            )
            db.commit()
    finally:
        db.close()

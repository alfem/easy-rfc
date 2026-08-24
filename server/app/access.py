"""Reglas de acceso a documentos."""

from sqlalchemy.orm import Session

from . import models


def document_accessible(user: models.User, document: models.Document, db: Session) -> bool:
    """Un usuario solo puede ver/comentar un documento si es admin o si el
    documento está asignado a un grupo del que es miembro."""
    if user.is_admin:
        return True
    if document.group_id is None:
        return False
    return (
        db.query(models.group_members)
        .filter(
            models.group_members.c.group_id == document.group_id,
            models.group_members.c.user_id == user.id,
        )
        .first()
        is not None
    )

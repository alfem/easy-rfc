"""Reglas de acceso a documentos."""

from sqlalchemy.orm import Session

from . import models


def document_accessible(user: models.User, document: models.Document, db: Session) -> bool:
    """Un usuario puede ver/comentar un documento si es admin, si el documento
    no está asignado a ningún grupo, o si pertenece al grupo asignado."""
    if user.is_admin:
        return True
    if document.group_id is None:
        return True
    return (
        db.query(models.group_members)
        .filter(
            models.group_members.c.group_id == document.group_id,
            models.group_members.c.user_id == user.id,
        )
        .first()
        is not None
    )

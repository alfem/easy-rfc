"""Document activity logging (views and comments)."""

from sqlalchemy.orm import Session

from . import models


def log_event(db: Session, document_id: int, user_id: int, action: str) -> None:
    """Adds a view/comment event to the session; the caller commits."""
    db.add(
        models.DocumentEvent(
            document_id=document_id,
            user_id=user_id,
            action=action,
        )
    )

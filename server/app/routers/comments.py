"""Comentarios anclados, generales y respuestas encadenadas."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..access import document_accessible
from ..auth import get_current_user
from ..db import get_db

router = APIRouter(tags=["comments"])


def to_comment_out(c: models.Comment) -> schemas.CommentOut:
    return schemas.CommentOut(
        id=c.id,
        document_id=c.document_id,
        author_id=c.author_id,
        author_username=c.author.username if c.author else "",
        parent_id=c.parent_id,
        anchor_start=c.anchor_start,
        anchor_end=c.anchor_end,
        anchor_text=c.anchor_text,
        body=c.body,
        created_at=c.created_at,
    )


@router.get("/documents/{document_id}/comments", response_model=list[schemas.CommentOut])
def list_comments(
    document_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    document = db.get(models.Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Documento no encontrado")
    if not document_accessible(user, document, db):
        raise HTTPException(status_code=403, detail="No tienes acceso a este documento")
    comments = (
        db.query(models.Comment)
        .filter(models.Comment.document_id == document_id)
        .order_by(models.Comment.created_at)
        .all()
    )
    return [to_comment_out(c) for c in comments]


@router.post(
    "/documents/{document_id}/comments",
    response_model=schemas.CommentOut,
    status_code=201,
)
def create_comment(
    document_id: int,
    data: schemas.CommentCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    document = db.get(models.Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Documento no encontrado")
    if not document_accessible(user, document, db):
        raise HTTPException(status_code=403, detail="No tienes acceso a este documento")
    if document.debate_closed:
        raise HTTPException(status_code=400, detail="El debate está cerrado")

    comment = models.Comment(
        document_id=document_id,
        author_id=user.id,
        anchor_start=data.anchor_start,
        anchor_end=data.anchor_end,
        anchor_text=data.anchor_text,
        body=data.body,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return to_comment_out(comment)


@router.post("/comments/{comment_id}/reply", response_model=schemas.CommentOut, status_code=201)
def reply(
    comment_id: int,
    data: schemas.CommentReply,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    parent = db.get(models.Comment, comment_id)
    if parent is None:
        raise HTTPException(status_code=404, detail="Comentario no encontrado")
    document = db.get(models.Document, parent.document_id)
    if document is None or not document_accessible(user, document, db):
        raise HTTPException(status_code=403, detail="No tienes acceso a este documento")
    if document.debate_closed:
        raise HTTPException(status_code=400, detail="El debate está cerrado")

    reply_comment = models.Comment(
        document_id=parent.document_id,
        author_id=user.id,
        parent_id=parent.id,
        body=data.body,
    )
    db.add(reply_comment)
    db.commit()
    db.refresh(reply_comment)
    return to_comment_out(reply_comment)


@router.delete("/comments/{comment_id}", status_code=204)
def delete_comment(
    comment_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    comment = db.get(models.Comment, comment_id)
    if comment is None:
        raise HTTPException(status_code=404, detail="Comentario no encontrado")
    if comment.author_id != user.id and not user.is_admin:
        raise HTTPException(status_code=403, detail="No puedes eliminar este comentario")
    db.delete(comment)
    db.commit()

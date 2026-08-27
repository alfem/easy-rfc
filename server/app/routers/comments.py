"""Linked, general and threaded comments."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..access import document_accessible
from ..activity import log_event
from ..auth import get_current_user
from ..db import get_db

router = APIRouter(prefix="/api", tags=["comments"])


def to_comment_out(c: models.Comment) -> schemas.CommentOut:
    return schemas.CommentOut(
        id=c.id,
        document_id=c.document_id,
        author_id=c.author_id,
        author_username=c.author.username if c.author else "",
        parent_id=c.parent_id,
        link_start=c.link_start,
        link_end=c.link_end,
        link_text=c.link_text,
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
        raise HTTPException(status_code=404, detail="Document not found")
    if not document_accessible(user, document, db):
        raise HTTPException(status_code=403, detail="You do not have access to this document")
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
        raise HTTPException(status_code=404, detail="Document not found")
    if not document_accessible(user, document, db):
        raise HTTPException(status_code=403, detail="You do not have access to this document")
    if document.debate_closed:
        raise HTTPException(status_code=400, detail="The debate is closed")

    comment = models.Comment(
        document_id=document_id,
        author_id=user.id,
        link_start=data.link_start,
        link_end=data.link_end,
        link_text=data.link_text,
        body=data.body,
    )
    db.add(comment)
    log_event(db, document_id, user.id, "comment")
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
        raise HTTPException(status_code=404, detail="Comment not found")
    document = db.get(models.Document, parent.document_id)
    if document is None or not document_accessible(user, document, db):
        raise HTTPException(status_code=403, detail="You do not have access to this document")
    if document.debate_closed:
        raise HTTPException(status_code=400, detail="The debate is closed")

    reply_comment = models.Comment(
        document_id=parent.document_id,
        author_id=user.id,
        parent_id=parent.id,
        body=data.body,
    )
    db.add(reply_comment)
    log_event(db, parent.document_id, user.id, "comment")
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
        raise HTTPException(status_code=404, detail="Comment not found")
    if comment.author_id != user.id and not user.is_admin:
        raise HTTPException(status_code=403, detail="You cannot delete this comment")
    db.delete(comment)
    db.commit()

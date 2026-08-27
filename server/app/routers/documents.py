"""Documents: upload, list, detail, assignment and closing."""

import os
import re
import unicodedata

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from .. import models, schemas
from ..access import document_accessible
from ..activity import log_event
from ..auth import get_current_user, require_admin
from ..db import get_db
from ..git_repos import read_file_from_repo
from ..report import generate_report

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.get("", response_model=list[schemas.DocumentOut])
def list_documents(
    db: Session = Depends(get_db), user: models.User = Depends(get_current_user)
):
    q = db.query(models.Document)
    if not user.is_admin:
        member_group_ids = [g.id for g in user.groups]
        if not member_group_ids:
            return []
        q = q.filter(models.Document.group_id.in_(member_group_ids))
    return q.order_by(models.Document.created_at.desc()).all()


@router.get("/{document_id}", response_model=schemas.DocumentDetail)
def get_document(
    document_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    document = db.get(models.Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    if not document_accessible(user, document, db):
        raise HTTPException(status_code=403, detail="You do not have access to this document")
    log_event(db, document.id, user.id, "view")
    db.commit()
    return document


def _download_filename(document: models.Document, ext: str) -> str:
    base = document.title or f"document-{document.id}"
    # Normalize accents for an ASCII-safe filename.
    base = unicodedata.normalize("NFKD", base).encode("ascii", "ignore").decode()
    safe = re.sub(r"[^\w.\- ]+", "_", base).strip() or f"document-{document.id}"
    stem, existing = os.path.splitext(safe)
    if existing and existing.lower() in (".md", ".markdown", ".txt", ".pdf"):
        safe = stem
    return safe + ext


@router.get("/{document_id}/download")
def download_document(
    document_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    document = db.get(models.Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    if not document_accessible(user, document, db):
        raise HTTPException(status_code=403, detail="You do not have access to this document")
    log_event(db, document.id, user.id, "view")
    db.commit()
    return Response(
        content=document.content,
        media_type="text/markdown",
        headers={
            "Content-Disposition": f'attachment; filename="{_download_filename(document, ".md")}"'
        },
    )


@router.get("/{document_id}/report")
def document_report(
    document_id: int,
    include_comments: bool = True,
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
    events = (
        db.query(models.DocumentEvent)
        .filter(models.DocumentEvent.document_id == document_id)
        .order_by(models.DocumentEvent.created_at)
        .all()
    )
    try:
        pdf_bytes = generate_report(document, comments, include_comments, events)
    except Exception:
        raise HTTPException(status_code=500, detail="Error generating the PDF report")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{_download_filename(document, ".pdf")}"'
        },
    )


@router.post("/upload", response_model=schemas.DocumentDetail, status_code=201)
def upload_document(
    title: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    content = file.file.read().decode("utf-8")
    document = models.Document(
        title=title or file.filename or "Untitled",
        content=content,
        source_type="upload",
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


@router.post("/from-repo", response_model=schemas.DocumentDetail, status_code=201)
def create_from_repo(
    data: schemas.DocumentFromRepo,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    repo = db.get(models.Repo, data.repo_id)
    if repo is None:
        raise HTTPException(status_code=404, detail="Repository not found")
    try:
        content = read_file_from_repo(repo, data.source_path)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"Error reading from repository: {exc}")
    document = models.Document(
        title=data.title or os.path.basename(data.source_path),
        content=content,
        source_type="git",
        repo_id=repo.id,
        source_path=data.source_path,
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


@router.delete("/{document_id}", status_code=204)
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    document = db.get(models.Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    db.delete(document)
    db.commit()


@router.post("/{document_id}/assign", response_model=schemas.DocumentDetail)
def assign_document(
    document_id: int,
    data: schemas.DocumentAssign,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    document = db.get(models.Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    if data.group_id is not None and db.get(models.Group, data.group_id) is None:
        raise HTTPException(status_code=404, detail="Group not found")
    document.group_id = data.group_id
    document.deadline = data.deadline
    db.commit()
    db.refresh(document)
    return document


@router.post("/{document_id}/close", response_model=schemas.DocumentDetail)
def close_document(
    document_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    document = db.get(models.Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    document.debate_closed = True
    db.commit()
    db.refresh(document)
    return document


@router.post("/{document_id}/reopen", response_model=schemas.DocumentDetail)
def reopen_document(
    document_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    document = db.get(models.Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    document.debate_closed = False
    db.commit()
    db.refresh(document)
    return document

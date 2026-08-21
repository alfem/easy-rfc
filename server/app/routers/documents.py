"""Documentos: subida, listado, detalle, asignación y cierre."""

import os

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from .. import models, schemas
from ..access import document_accessible
from ..auth import get_current_user, require_admin
from ..db import get_db
from ..git_repos import read_file_from_repo

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("", response_model=list[schemas.DocumentOut])
def list_documents(
    db: Session = Depends(get_db), user: models.User = Depends(get_current_user)
):
    q = db.query(models.Document)
    if not user.is_admin:
        member_group_ids = [g.id for g in user.groups]
        if member_group_ids:
            q = q.filter(
                (models.Document.group_id.is_(None))
                | (models.Document.group_id.in_(member_group_ids))
            )
        else:
            q = q.filter(models.Document.group_id.is_(None))
    return q.order_by(models.Document.created_at.desc()).all()


@router.get("/{document_id}", response_model=schemas.DocumentDetail)
def get_document(
    document_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    document = db.get(models.Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Documento no encontrado")
    if not document_accessible(user, document, db):
        raise HTTPException(status_code=403, detail="No tienes acceso a este documento")
    return document


@router.post("/upload", response_model=schemas.DocumentDetail, status_code=201)
def upload_document(
    title: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    content = file.file.read().decode("utf-8")
    document = models.Document(
        title=title or file.filename or "Sin título",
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
        raise HTTPException(status_code=404, detail="Repositorio no encontrado")
    try:
        content = read_file_from_repo(repo, data.source_path)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"Error al leer del repo: {exc}")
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
        raise HTTPException(status_code=404, detail="Documento no encontrado")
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
        raise HTTPException(status_code=404, detail="Documento no encontrado")
    if data.group_id is not None and db.get(models.Group, data.group_id) is None:
        raise HTTPException(status_code=404, detail="Grupo no encontrado")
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
        raise HTTPException(status_code=404, detail="Documento no encontrado")
    document.debate_closed = True
    db.commit()
    db.refresh(document)
    return document

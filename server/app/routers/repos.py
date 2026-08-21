"""Repositorios fuente Git (solo administradores)."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..auth import require_admin
from ..db import get_db
from ..git_repos import sync_repo

router = APIRouter(prefix="/repos", tags=["repos"])


@router.get("", response_model=list[schemas.RepoOut])
def list_repos(
    db: Session = Depends(get_db), _: models.User = Depends(require_admin)
):
    return db.query(models.Repo).order_by(models.Repo.name).all()


@router.post("", response_model=schemas.RepoOut, status_code=201)
def create_repo(
    data: schemas.RepoCreate,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    repo = models.Repo(
        name=data.name,
        url=data.url,
        username=data.username,
        credential=data.credential,
    )
    db.add(repo)
    db.commit()
    db.refresh(repo)
    return repo


@router.delete("/{repo_id}", status_code=204)
def delete_repo(
    repo_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    repo = db.get(models.Repo, repo_id)
    if repo is None:
        raise HTTPException(status_code=404, detail="Repositorio no encontrado")
    db.delete(repo)
    db.commit()


@router.post("/{repo_id}/sync", response_model=schemas.RepoOut)
def sync(
    repo_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    repo = db.get(models.Repo, repo_id)
    if repo is None:
        raise HTTPException(status_code=404, detail="Repositorio no encontrado")
    try:
        sync_repo(repo)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"Error al sincronizar: {exc}")
    repo.last_synced_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(repo)
    return repo

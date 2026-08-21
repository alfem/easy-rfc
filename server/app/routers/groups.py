"""Gestión de grupos y sus miembros (solo administradores)."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..auth import require_admin
from ..db import get_db

router = APIRouter(prefix="/groups", tags=["groups"])


@router.get("", response_model=list[schemas.GroupOut])
def list_groups(
    db: Session = Depends(get_db), _: models.User = Depends(require_admin)
):
    return db.query(models.Group).order_by(models.Group.name).all()


@router.post("", response_model=schemas.GroupOut, status_code=201)
def create_group(
    data: schemas.GroupCreate,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    if db.query(models.Group).filter(models.Group.name == data.name).first() is not None:
        raise HTTPException(status_code=400, detail="El grupo ya existe")
    group = models.Group(name=data.name, description=data.description)
    db.add(group)
    db.commit()
    db.refresh(group)
    return group


@router.delete("/{group_id}", status_code=204)
def delete_group(
    group_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    group = db.get(models.Group, group_id)
    if group is None:
        raise HTTPException(status_code=404, detail="Grupo no encontrado")
    db.delete(group)
    db.commit()


@router.put("/{group_id}/members", response_model=schemas.GroupOut)
def set_members(
    group_id: int,
    data: schemas.GroupMembersUpdate,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    group = db.get(models.Group, group_id)
    if group is None:
        raise HTTPException(status_code=404, detail="Grupo no encontrado")
    members = (
        db.query(models.User).filter(models.User.id.in_(data.member_ids)).all()
        if data.member_ids
        else []
    )
    group.members = members
    db.commit()
    db.refresh(group)
    return group

"""User management (administrators only)."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..auth import hash_password, require_admin
from ..db import get_db

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("", response_model=list[schemas.UserOut])
def list_users(
    db: Session = Depends(get_db), _: models.User = Depends(require_admin)
):
    return db.query(models.User).order_by(models.User.username).all()


@router.post("", response_model=schemas.UserOut, status_code=201)
def create_user(
    data: schemas.UserCreate,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    if (
        db.query(models.User).filter(models.User.username == data.username).first()
        is not None
    ):
        raise HTTPException(status_code=400, detail="User already exists")

    source = data.source if data.source in ("local", "ldap") else "local"
    if source == "local" and not data.password:
        raise HTTPException(
            status_code=400, detail="Password is required for local users"
        )

    user = models.User(
        username=data.username,
        email=data.email,
        password_hash=hash_password(data.password) if source == "local" else "",
        is_admin=data.is_admin,
        source=source,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.patch("/{user_id}", response_model=schemas.UserOut)
def update_user(
    user_id: int,
    data: schemas.UserUpdate,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    user = db.get(models.User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    if data.email is not None:
        user.email = data.email
    if data.password is not None:
        user.password_hash = hash_password(data.password)
    if data.is_admin is not None:
        user.is_admin = data.is_admin
    db.commit()
    db.refresh(user)
    return user


@router.put("/{user_id}/groups", response_model=schemas.UserOut)
def set_user_groups(
    user_id: int,
    data: schemas.UserGroupsUpdate,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    user = db.get(models.User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    groups = (
        db.query(models.Group).filter(models.Group.id.in_(data.group_ids)).all()
        if data.group_ids
        else []
    )
    user.groups = groups
    db.commit()
    db.refresh(user)
    return user


@router.delete("/{user_id}", status_code=204)
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current: models.User = Depends(require_admin),
):
    if user_id == current.id:
        raise HTTPException(status_code=400, detail="You cannot delete yourself")
    user = db.get(models.User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    db.delete(user)
    db.commit()

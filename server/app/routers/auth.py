"""Rutas de autenticación."""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from .. import ldap, models, schemas
from ..auth import create_access_token, get_current_user, verify_password
from ..db import get_db

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/token", response_model=schemas.Token)
def login(
    form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)
):
    user = (
        db.query(models.User).filter(models.User.username == form.username).first()
    )
    settings = ldap.get_ldap_settings(db)

    # 1) LDAP (si está habilitado) solo para usuarios ya dados de alta con origen LDAP.
    if ldap.ldap_enabled(settings) and user is not None and user.source == "ldap":
        if ldap.authenticate_ldap(form.username, form.password, settings):
            return schemas.Token(access_token=create_access_token(user.id))

    # 2) Usuarios locales.
    if (
        user is not None
        and user.source == "local"
        and verify_password(form.password, user.password_hash)
    ):
        return schemas.Token(access_token=create_access_token(user.id))

    raise HTTPException(status_code=400, detail="Usuario o contraseña incorrectos")


@router.get("/me", response_model=schemas.UserOut)
def me(user: models.User = Depends(get_current_user)):
    return user

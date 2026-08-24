"""Configuración LDAP (solo administradores)."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import ldap, models
from ..auth import require_admin
from ..db import get_db

router = APIRouter(prefix="/ldap", tags=["ldap"])


def _save(db: Session, data: dict) -> None:
    for key, value in data.items():
        if not isinstance(key, str) or not key.startswith("ldap."):
            continue
        if key == "ldap.bind_password" and value == "":
            continue  # dejar en blanco = no cambiar
        row = db.get(models.Setting, key)
        if row is None:
            db.add(models.Setting(key=key, value=str(value)))
        else:
            row.value = str(value)
    db.commit()


def _public_settings(settings: dict[str, str]) -> dict[str, str]:
    # No devolver la contraseña de bind.
    settings = dict(settings)
    settings["ldap.bind_password"] = ""
    return settings


@router.get("/settings")
def get_settings(
    db: Session = Depends(get_db), _: models.User = Depends(require_admin)
):
    return _public_settings(ldap.get_ldap_settings(db))


@router.put("/settings")
def update_settings(
    data: dict,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    _save(db, data)
    return _public_settings(ldap.get_ldap_settings(db))

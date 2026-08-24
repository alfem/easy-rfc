"""Autenticación LDAP configurable desde la interfaz de administración.

Sigue el patrón de validación usado en la organización: buscar el DN del usuario
en el árbol y luego hacer bind con sus credenciales (ver test-login-ldap.py).
Los fallos se registran en el log para poder diagnosticarlos.
"""

from __future__ import annotations

import logging

from sqlalchemy.orm import Session

from . import models

logger = logging.getLogger("easy-rfc.ldap")

DEFAULT_SETTINGS: dict[str, str] = {
    "ldap.enabled": "false",
    "ldap.server": "ldap://localhost:389",
    "ldap.base_dn": "dc=example,dc=com",
    "ldap.bind_dn": "",
    "ldap.bind_password": "",
    "ldap.user_filter": "(uid={username})",
    "ldap.use_ssl": "false",
}

_PREFIX = "ldap."


def _escape_ldap(value: str) -> str:
    """Escapa caracteres especiales en un valor para un filtro LDAP."""
    for src, dst in (
        ("\\", "\\5c"),
        ("*", "\\2a"),
        ("(", "\\28"),
        (")", "\\29"),
        ("\0", "\\00"),
    ):
        value = value.replace(src, dst)
    return value


def get_ldap_settings(db: Session) -> dict[str, str]:
    """Devuelve los ajustes LDAP persistidos, sobre los valores por defecto."""
    settings = dict(DEFAULT_SETTINGS)
    rows = (
        db.query(models.Setting)
        .filter(models.Setting.key.like(_PREFIX + "%"))
        .all()
    )
    for row in rows:
        settings[row.key] = row.value
    return settings


def ldap_enabled(settings: dict[str, str]) -> bool:
    return settings.get("ldap.enabled", "false").strip().lower() == "true"


def authenticate_ldap(username: str, password: str, settings: dict[str, str]) -> bool:
    """Devuelve True si las credenciales son válidas contra el LDAP configurado."""
    if not username or not password:
        logger.warning("LDAP: username o password vacíos")
        return False
    try:
        from ldap3 import ANONYMOUS, NONE, SIMPLE, SUBTREE, Connection, Server

        use_ssl = settings.get("ldap.use_ssl", "false").strip().lower() == "true"
        server_url = settings["ldap.server"]
        logger.info("LDAP: conectando a %s (ssl=%s)", server_url, use_ssl)
        server = Server(
            server_url,
            use_ssl=use_ssl,
            get_info=NONE,
            connect_timeout=10,
        )

        bind_user = settings["ldap.bind_dn"] or None
        bind_password = settings["ldap.bind_password"] or None
        auth = SIMPLE if bind_user else ANONYMOUS

        # 1) Buscar el DN del usuario en el árbol (bind de servicio o anónimo).
        conn = Connection(
            server,
            user=bind_user,
            password=bind_password,
            authentication=auth,
            receive_timeout=10,
        )
        if not conn.bind():
            logger.warning(
                "LDAP: fallo en el bind de búsqueda (auth=%s): %s",
                auth,
                conn.result,
            )
            return False

        search_filter = settings["ldap.user_filter"].replace(
            "{username}", _escape_ldap(username)
        )
        logger.info(
            "LDAP: buscando filtro '%s' bajo base '%s'",
            search_filter,
            settings["ldap.base_dn"],
        )
        conn.search(
            search_base=settings["ldap.base_dn"],
            search_filter=search_filter,
            search_scope=SUBTREE,
            attributes=[],
        )
        if not conn.entries:
            logger.warning(
                "LDAP: usuario '%s' no encontrado (filtro '%s', base '%s')",
                username,
                search_filter,
                settings["ldap.base_dn"],
            )
            conn.unbind()
            return False
        user_dn = conn.entries[0].entry_dn
        logger.info("LDAP: DN encontrado: %s", user_dn)
        conn.unbind()

        # 2) Bind con las credenciales reales del usuario.
        user_conn = Connection(
            server,
            user=user_dn,
            password=password,
            authentication=SIMPLE,
            receive_timeout=10,
        )
        if user_conn.bind():
            logger.info("LDAP: login correcto para '%s'", username)
            user_conn.unbind()
            return True
        logger.warning("LDAP: credenciales incorrectas para '%s' (DN %s)", username, user_dn)
        return False
    except Exception as exc:
        logger.exception("LDAP: error inesperado validando '%s': %s", username, exc)
        return False

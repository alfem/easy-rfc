"""Punto de extensión para autenticación LDAP.

En la primera versión solo se define la interfaz; el binding real se implementa
en el Hito 4. La configuración (servidor, puerto, base_dn, ...) se expondrá desde
la interfaz de administración.
"""


def authenticate_ldap(username: str, password: str) -> bool:
    """Devuelve True si las credenciales son válidas contra el LDAP configurado.

    Por ahora no hay implementación real: siempre devuelve False.
    """
    return False

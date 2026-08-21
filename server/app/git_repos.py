"""Operaciones con repositorios Git (clonado/sincronización)."""

from __future__ import annotations

import os
import re

from . import models
from .config import settings

# Sanitiza el nombre de un repo para usarlo como nombre de carpeta local.
_INVALID = re.compile(r"[^A-Za-z0-9._-]+")


def _local_path(repo: models.Repo) -> str:
    safe = _INVALID.sub("_", repo.name) or f"repo_{repo.id}"
    return os.path.join(settings.data_dir, "repos", f"{safe}_{repo.id}")


def _auth_url(repo: models.Repo) -> str:
    """Inyecta credenciales en la URL si se han indicado."""
    if not repo.credential:
        return repo.url
    if repo.username and "@" not in repo.url:
        # Inserta usuario:token en la parte de host.
        marker = "://"
        idx = repo.url.index(marker) + len(marker)
        return repo.url[:idx] + f"{repo.username}:{repo.credential}@" + repo.url[idx:]
    return repo.url


def sync_repo(repo: models.Repo) -> str:
    """Clona (o hace pull) del repo y devuelve la ruta local de trabajo."""
    import git  # importación diferida para no exigir GitPython en tests sin red

    path = _local_path(repo)
    os.makedirs(os.path.dirname(path), exist_ok=True)

    if os.path.isdir(os.path.join(path, ".git")):
        origin = git.Repo(path).remotes.origin
        origin.set_url(_auth_url(repo))
        origin.pull()
    else:
        git.Repo.clone_from(_auth_url(repo), path)

    return path


def read_file_from_repo(repo: models.Repo, source_path: str) -> str:
    """Devuelve el contenido de un archivo dentro del clon local del repo."""
    path = sync_repo(repo)
    full = os.path.normpath(os.path.join(path, source_path))
    if not full.startswith(os.path.normpath(path)):
        raise ValueError("source_path fuera del repositorio")
    with open(full, encoding="utf-8") as fh:
        return fh.read()

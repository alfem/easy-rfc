"""Git repository operations (clone/sync)."""

from __future__ import annotations

import os
import re

from . import models
from .config import settings

# Sanitizes a repo name for use as a local folder name.
_INVALID = re.compile(r"[^A-Za-z0-9._-]+")


def _local_path(repo: models.Repo) -> str:
    safe = _INVALID.sub("_", repo.name) or f"repo_{repo.id}"
    return os.path.join(settings.data_dir, "repos", f"{safe}_{repo.id}")


def _auth_url(repo: models.Repo) -> str:
    """Injects credentials into the URL if they have been provided."""
    if not repo.credential:
        return repo.url
    if repo.username and "@" not in repo.url:
        # Inserts user:token into the host part.
        marker = "://"
        idx = repo.url.index(marker) + len(marker)
        return repo.url[:idx] + f"{repo.username}:{repo.credential}@" + repo.url[idx:]
    return repo.url


def sync_repo(repo: models.Repo) -> str:
    """Clones (or pulls) the repo and returns the local working path."""
    import git  # deferred import so GitPython isn't required in offline tests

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
    """Returns the content of a file inside the repo's local clone."""
    path = sync_repo(repo)
    full = os.path.normpath(os.path.join(path, source_path))
    if not full.startswith(os.path.normpath(path)):
        raise ValueError("source_path outside the repository")
    with open(full, encoding="utf-8") as fh:
        return fh.read()

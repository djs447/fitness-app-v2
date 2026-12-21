"""Where original .FIT files are stored (ADR-0003, NFR-SEC-006)."""

import secrets

from django.core.files.storage import Storage, storages
from django.db.models import Model
from django.utils import timezone


def fit_file_storage() -> Storage:
    """Return the private storage original .FIT files live in.

    Returns:
        The "fit_files" storage, which has no public URL.
    """
    return storages["fit_files"]


def fit_file_path(instance: Model, filename: str) -> str:
    """Name a stored .FIT file by upload month and a random token.

    The User's own file name is never used, so it cannot leak or collide.

    Args:
        instance: The Workout the file belongs to (unused).
        filename: The name the file was uploaded with (unused).

    Returns:
        A path such as "2026/12/3f9c….fit".
    """
    return f"{timezone.now():%Y/%m}/{secrets.token_hex(16)}.fit"

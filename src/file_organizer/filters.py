"""Which files to leave alone."""

import stat
from pathlib import Path


def is_hidden(path: Path) -> bool:
    """Hidden the Unix way (name starts with a dot) or with the Windows hidden attribute."""
    if path.name.startswith("."):
        return True
    attributes = getattr(path.stat(), "st_file_attributes", 0)  # Only exists on Windows.
    return bool(attributes & stat.FILE_ATTRIBUTE_HIDDEN)


def skip_reason(path: Path) -> str | None:
    """Why a file should not be moved, or None if it is fine to move."""
    if not path.is_file():
        return "not a file"
    if is_hidden(path):
        return "hidden"
    return None

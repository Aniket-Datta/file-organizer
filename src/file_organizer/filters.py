"""Which files to leave alone."""

from pathlib import Path


def is_hidden(path: Path) -> bool:
    """Hidden the Unix way: the name starts with a dot."""
    return path.name.startswith(".")


def skip_reason(path: Path) -> str | None:
    """Why a file should not be moved, or None if it is fine to move."""
    if not path.is_file():
        return "not a file"
    if is_hidden(path):
        return "hidden"
    return None

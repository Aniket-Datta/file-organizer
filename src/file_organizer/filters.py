"""Which files to leave alone."""

import stat
from pathlib import Path

# Browsers and download managers use these while a download is still running.
UNFINISHED_DOWNLOAD_EXTENSIONS = {
    ".crdownload",  # Chrome, Edge
    ".part",        # Firefox
    ".partial",     # older Edge / IE
    ".download",    # Safari
    ".opdownload",  # Opera
    ".tmp",
    ".!ut",         # uTorrent
    ".aria2",
}

# Files the operating system creates and expects to find where it put them.
SYSTEM_FILES = {"desktop.ini", "thumbs.db", ".ds_store"}


def is_hidden(path: Path) -> bool:
    """Hidden the Unix way (name starts with a dot) or with the Windows hidden attribute."""
    if path.name.startswith("."):
        return True
    attributes = getattr(path.stat(), "st_file_attributes", 0)  # Only exists on Windows.
    return bool(attributes & stat.FILE_ATTRIBUTE_HIDDEN)


def skip_reason(path: Path) -> str | None:
    """Why a file should not be moved, or None if it is fine to move."""
    if path.is_symlink():
        return "link"
    if not path.is_file():
        return "not a file"
    if path.name.lower() in SYSTEM_FILES:
        return "system file"
    if is_hidden(path):
        return "hidden"
    if path.suffix.lower() in UNFINISHED_DOWNLOAD_EXTENSIONS:
        return "unfinished download"
    return None

"""Which category folder each kind of file belongs in."""

import re
from pathlib import Path

DEFAULT_CATEGORIES: dict[str, list[str]] = {
    "Images": [
        ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg", ".heic", ".heif",
        ".tif", ".tiff", ".ico", ".raw", ".avif",
    ],
    "Documents": [
        ".pdf", ".doc", ".docx", ".odt", ".rtf", ".txt", ".md", ".epub",
        ".xls", ".xlsx", ".ods", ".csv", ".ppt", ".pptx", ".odp",
    ],
    "Videos": [".mp4", ".mkv", ".mov", ".avi", ".wmv", ".webm", ".m4v", ".flv", ".3gp", ".mpg", ".mpeg"],
    "Audio": [".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a", ".wma", ".opus", ".aiff", ".m4b"],
    "Archives": [
        ".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz", ".tgz",
        ".tar.gz", ".tar.bz2", ".tar.xz",
    ],
    "Code": [
        ".py", ".ipynb", ".js", ".ts", ".html", ".css", ".json", ".xml", ".yaml", ".yml",
        ".toml", ".java", ".c", ".cpp", ".h", ".cs", ".go", ".rs", ".sh", ".ps1", ".sql",
        ".kt", ".swift", ".rb", ".php",
    ],
    "Installers": [".exe", ".msi", ".dmg", ".pkg", ".deb", ".rpm", ".apk", ".appimage"],
}

OTHER = "Other"

# One extension part: a dot followed by letters/digits only. This keeps names
# like "version 1.2 notes" from being treated as having the extension ".2 notes".
_PART = re.compile(r"\.[A-Za-z0-9]+")


def split_name(name: str) -> tuple[str, str]:
    """Split a file name into (stem, extension), keeping the original case.

    Two-part extensions such as ".tar.gz" stay together:
    "backup.tar.gz" -> ("backup", ".tar.gz"), "README" -> ("README", "").
    """
    if name.startswith(".") and name.count(".") == 1:
        return name, ""  # A hidden file such as ".bashrc" has no extension.
    stem, dot, last = name.rpartition(".")
    if not dot or not stem or not _PART.fullmatch(dot + last):
        return name, ""
    inner_stem, inner_dot, inner = stem.rpartition(".")
    if inner_dot and inner_stem and inner.lower() == "tar":
        return inner_stem, f".{inner}.{last}"
    return stem, f".{last}"


def get_extension(path: Path) -> str:
    """The lowercase extension of a file, or "" if it has none."""
    return split_name(path.name)[1].lower()


def build_lookup(categories: dict[str, list[str]]) -> dict[str, str]:
    """Turn {category: [extensions]} into {extension: category} for fast lookups."""
    lookup: dict[str, str] = {}
    for category, extensions in categories.items():
        for extension in extensions:
            lookup[extension.lower()] = category
    return lookup


def categorize(path: Path, lookup: dict[str, str]) -> str:
    """Return the category for a file, or "Other" when its extension is unknown."""
    extension = get_extension(path)
    if extension in lookup:
        return lookup[extension]
    # ".tar.zst" isn't listed, but its last part may be (".zst" isn't, ".gz" is).
    last_part = "." + extension.rsplit(".", 1)[-1] if extension else ""
    return lookup.get(last_part, OTHER)

"""Which category folder each kind of file belongs in."""

DEFAULT_CATEGORIES: dict[str, list[str]] = {
    "Images": [
        ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg", ".heic", ".heif",
        ".tif", ".tiff", ".ico", ".raw", ".avif",
    ],
    "Documents": [
        ".pdf", ".doc", ".docx", ".odt", ".rtf", ".txt", ".md", ".epub",
        ".xls", ".xlsx", ".ods", ".csv", ".ppt", ".pptx", ".odp",
    ],
    "Videos": [".mp4", ".mkv", ".mov", ".avi", ".wmv", ".webm", ".m4v", ".flv", ".3gp"],
    "Audio": [".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a", ".wma", ".opus"],
    "Archives": [
        ".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz", ".tgz",
        ".tar.gz", ".tar.bz2", ".tar.xz",
    ],
    "Code": [
        ".py", ".ipynb", ".js", ".ts", ".html", ".css", ".json", ".xml", ".yaml", ".yml",
        ".toml", ".java", ".c", ".cpp", ".h", ".cs", ".go", ".rs", ".sh", ".ps1", ".sql",
    ],
    "Installers": [".exe", ".msi", ".dmg", ".pkg", ".deb", ".rpm", ".apk", ".appimage"],
}

OTHER = "Other"

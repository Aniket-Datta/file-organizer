"""Optional config file for custom categories.

Example config.toml:

    [categories]
    Books = [".epub", ".mobi"]     # a new category
    Images = [".psd"]              # extra extensions for an existing one

Extensions you list are added to that category and taken out of any other,
so ".epub" above moves from Documents to Books.
"""

import tomllib
from pathlib import Path

from .categories import DEFAULT_CATEGORIES
from .history import state_dir

# Characters Windows doesn't allow in folder names (and "/" which no system allows).
_BAD_FOLDER_CHARS = set('<>:"/\\|?*')


class ConfigError(Exception):
    """The config file is missing or not in the expected shape."""


def default_config_path() -> Path:
    return state_dir() / "config.toml"


def _check_category(name: object) -> str:
    if (
        not isinstance(name, str)
        or not name.strip()
        or name in {".", ".."}
        or _BAD_FOLDER_CHARS & set(name)
        or name != name.strip()
    ):
        raise ConfigError(f"{name!r} can't be used as a folder name")
    return name


def _check_extension(category: str, extension: object) -> str:
    if (
        not isinstance(extension, str)
        or not extension.startswith(".")
        or len(extension) < 2
        or any(c.isspace() for c in extension)
    ):
        raise ConfigError(f'in "{category}": {extension!r} is not an extension like ".pdf"')
    return extension.lower()


def load_categories(path: Path | None) -> dict[str, list[str]]:
    """The default categories, changed by the config file at path (if given)."""
    categories = {name: list(extensions) for name, extensions in DEFAULT_CATEGORIES.items()}
    if path is None:
        return categories

    try:
        with path.open("rb") as f:
            data = tomllib.load(f)
    except FileNotFoundError:
        raise ConfigError(f"config file not found: {path}") from None
    except tomllib.TOMLDecodeError as error:
        raise ConfigError(f"{path} is not valid TOML: {error}") from None

    custom = data.get("categories", {})
    if not isinstance(custom, dict):
        raise ConfigError("[categories] must be a table of  Name = [\".ext\", ...]")

    for raw_name, raw_extensions in custom.items():
        name = _check_category(raw_name)
        if not isinstance(raw_extensions, list):
            raise ConfigError(f'"{name}" must be a list of extensions, like [".pdf"]')
        extensions = [_check_extension(name, e) for e in raw_extensions]

        # Take these extensions out of every other category...
        for other, other_extensions in categories.items():
            if other != name:
                categories[other] = [e for e in other_extensions if e not in extensions]
        # ...and add them to this one.
        existing = categories.setdefault(name, [])
        existing.extend(e for e in extensions if e not in existing)

    return categories

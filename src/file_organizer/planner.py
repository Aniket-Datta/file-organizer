"""Works out what to move where, without touching the disk.

Keeping planning separate from moving is what makes the dry run trustworthy:
the dry run prints exactly the plan that --apply would carry out.
"""

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from .categories import categorize, split_name
from .filters import skip_reason


@dataclass(frozen=True)
class Move:
    source: Path
    destination: Path
    category: str


@dataclass
class Plan:
    folder: Path
    moves: list[Move] = field(default_factory=list)
    skipped: list[tuple[Path, str]] = field(default_factory=list)


def _key(path: Path) -> str:
    # Windows and macOS treat "A.jpg" and "a.jpg" as the same file, so compare without case.
    return str(path).casefold()


def unique_destination(destination: Path, taken: set[str] = frozenset()) -> Path:
    """Return destination, or "name (1).ext", "name (2).ext"... if that name is in use.

    A name is in use if a file already exists there or another planned move goes there.
    """
    stem, extension = split_name(destination.name)
    candidate = destination
    number = 1
    while candidate.exists() or _key(candidate) in taken:
        candidate = destination.with_name(f"{stem} ({number}){extension}")
        number += 1
    return candidate


def month_folder(path: Path) -> str:
    """"2026-12" for a file last modified in December 2026."""
    return datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m")


def plan_moves(folder: Path, lookup: dict[str, str], by_date: bool = False) -> Plan:
    """Plan a move for every loose file in folder into folder/<Category>/.

    With by_date, files go one level deeper, into folder/<Category>/<YYYY-MM>/.
    """
    plan = Plan(folder)
    taken: set[str] = set()

    for path in sorted(folder.iterdir(), key=lambda p: p.name.casefold()):
        if path.is_dir() and not path.is_symlink():
            continue  # Folders, including the category folders, are never touched.
        reason = skip_reason(path)
        if reason:
            plan.skipped.append((path, reason))
            continue

        category = categorize(path, lookup)
        target_folder = folder / category
        if target_folder.exists() and not target_folder.is_dir():
            # A file called e.g. "Other" sits where the category folder needs to go.
            plan.skipped.append((path, f'a file named "{category}" is in the way'))
            continue

        if by_date:
            target_folder = target_folder / month_folder(path)
        destination = unique_destination(target_folder / path.name, taken)
        taken.add(_key(destination))
        plan.moves.append(Move(path, destination, category))

    return plan

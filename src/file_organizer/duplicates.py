"""Finds files with identical contents. It only reports them: nothing is deleted."""

import hashlib
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from .filters import skip_reason


@dataclass
class DuplicateGroup:
    size: int
    paths: list[Path]

    @property
    def wasted(self) -> int:
        """Bytes you'd get back by keeping just one copy."""
        return self.size * (len(self.paths) - 1)


def file_hash(path: Path) -> str:
    """SHA-256 of a file, read in chunks so even huge videos use little memory."""
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def _candidate_files(folder: Path, recursive: bool) -> Iterable[Path]:
    paths = folder.rglob("*") if recursive else folder.iterdir()
    for path in paths:
        if skip_reason(path) is None:
            yield path


def find_duplicates(folder: Path, recursive: bool = False) -> list[DuplicateGroup]:
    # Step 1: group by size. Files of different sizes can't be identical, and
    # reading a size is far cheaper than reading the whole file.
    by_size: dict[int, list[Path]] = defaultdict(list)
    for path in _candidate_files(folder, recursive):
        size = path.stat().st_size
        if size > 0:  # Empty files are all "identical" but not worth reporting.
            by_size[size].append(path)

    # Step 2: only for sizes shared by 2+ files, compare contents by hash.
    groups: list[DuplicateGroup] = []
    for size, paths in by_size.items():
        if len(paths) < 2:
            continue
        by_hash: dict[str, list[Path]] = defaultdict(list)
        for path in paths:
            try:
                by_hash[file_hash(path)].append(path)
            except OSError:
                continue  # Unreadable (e.g. locked); leave it out.
        for same in by_hash.values():
            if len(same) > 1:
                groups.append(DuplicateGroup(size, sorted(same)))

    # Biggest wins first.
    return sorted(groups, key=lambda g: (-g.wasted, g.paths[0]))

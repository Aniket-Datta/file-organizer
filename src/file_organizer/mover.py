"""Carries out a plan: moves the files and logs what was done."""

from dataclasses import dataclass, field
from pathlib import Path

from .history import save_log
from .planner import Move, Plan, unique_destination


@dataclass
class Result:
    moved: list[Move] = field(default_factory=list)
    failed: list[tuple[Move, str]] = field(default_factory=list)
    log_path: Path | None = None


def _make_folders(folder: Path, created: list[Path]) -> None:
    """Create folder and any missing parents, remembering which ones were new."""
    missing = []
    while not folder.exists():
        missing.append(folder)
        folder = folder.parent
    for new_folder in reversed(missing):
        new_folder.mkdir()
        created.append(new_folder)


def apply_plan(plan: Plan) -> Result:
    result = Result()
    created_folders: list[Path] = []
    try:
        for move in plan.moves:
            try:
                _make_folders(move.destination.parent, created_folders)
                # A file may have appeared there since the plan was made: never overwrite it.
                destination = unique_destination(move.destination)
                move.source.rename(destination)
            except OSError as error:
                # For example, the file is open in another program. Skip it and carry on.
                result.failed.append((move, error.strerror or str(error)))
            else:
                result.moved.append(Move(move.source, destination, move.category))
    finally:
        # Runs even if the user presses Ctrl+C, so whatever was moved can still be undone.
        if result.moved:
            moves = [(m.source, m.destination) for m in result.moved]
            result.log_path = save_log(plan.folder, moves, created_folders)
        else:
            # Nothing moved, so don't leave empty category folders behind.
            for folder in reversed(created_folders):
                try:
                    folder.rmdir()
                except OSError:
                    pass
    return result

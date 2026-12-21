"""Puts files back where they were before a run."""

from dataclasses import dataclass, field
from pathlib import Path

from .history import RunLog, keep_only, mark_undone


@dataclass
class UndoResult:
    restored: int = 0
    problems: list[str] = field(default_factory=list)
    finished: bool = True  # False if some moves are still left to undo.


def undo_run(log: RunLog) -> UndoResult:
    result = UndoResult()
    still_to_undo: list[tuple[Path, Path]] = []

    # Undo in reverse order, the way you'd unpack a stack of boxes.
    for original, moved_to in reversed(log.moves):
        if not moved_to.exists():
            # Deleted or moved by hand since the run: nothing left to put back.
            result.problems.append(f"{moved_to} no longer exists, so it can't be put back")
        elif original.exists():
            result.problems.append(
                f"a new file is already at {original}, so {moved_to.name} was left where it is"
            )
            still_to_undo.append((original, moved_to))
        else:
            try:
                moved_to.rename(original)
            except OSError as error:
                result.problems.append(f"could not move {moved_to.name} back: {error.strerror or error}")
                still_to_undo.append((original, moved_to))
            else:
                result.restored += 1

    # Remove the category folders this run created, but only if they're now empty.
    for folder in reversed(log.created_folders):
        try:
            folder.rmdir()
        except OSError:
            pass

    if still_to_undo:
        still_to_undo.reverse()  # Back to the original order.
        keep_only(log, still_to_undo)
        result.finished = False
    else:
        mark_undone(log)
    return result

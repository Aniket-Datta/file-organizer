"""Run logs: every --apply run is written down so it can be undone later."""

import json
import os
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

LOG_VERSION = 1
UNDONE_SUFFIX = ".undone.json"


def state_dir() -> Path:
    """Where logs (and the optional config file) live. FILE_ORGANIZER_HOME overrides it."""
    if override := os.environ.get("FILE_ORGANIZER_HOME"):
        return Path(override)
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state")
    return base / "file-organizer"


def logs_dir() -> Path:
    return state_dir() / "logs"


@dataclass
class RunLog:
    path: Path
    folder: Path
    created: datetime
    moves: list[tuple[Path, Path]]  # (where the file was, where it went)
    created_folders: list[Path]

    @property
    def undone(self) -> bool:
        return self.path.name.endswith(UNDONE_SUFFIX)


def _write(path: Path, folder: Path, created: datetime, moves, created_folders) -> None:
    data = {
        "version": LOG_VERSION,
        "folder": str(folder),
        "created": created.isoformat(timespec="seconds"),
        "moves": [{"from": str(source), "to": str(destination)} for source, destination in moves],
        "created_folders": [str(f) for f in created_folders],
    }
    # Write to a temporary file first, so a crash can never leave a half-written log.
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2), encoding="utf-8")
    temporary.replace(path)


def save_log(folder: Path, moves: list[tuple[Path, Path]], created_folders: list[Path]) -> Path:
    """Record a run and return the log file's path."""
    directory = logs_dir()
    directory.mkdir(parents=True, exist_ok=True)
    now = datetime.now()
    path = directory / f"{now:%Y%m%d-%H%M%S-%f}.json"  # Sorts by time.
    _write(path, folder, now, moves, created_folders)
    return path


def load_log(path: Path) -> RunLog:
    data = json.loads(path.read_text(encoding="utf-8"))
    return RunLog(
        path=path,
        folder=Path(data["folder"]),
        created=datetime.fromisoformat(data["created"]),
        moves=[(Path(m["from"]), Path(m["to"])) for m in data["moves"]],
        created_folders=[Path(f) for f in data["created_folders"]],
    )


def list_logs() -> list[RunLog]:
    """All runs, newest first."""
    directory = logs_dir()
    if not directory.is_dir():
        return []
    return [load_log(p) for p in sorted(directory.glob("*.json"), reverse=True)]


def latest_pending_log() -> RunLog | None:
    """The most recent run that hasn't been undone yet."""
    return next((log for log in list_logs() if not log.undone), None)


def mark_undone(log: RunLog) -> None:
    log.path.replace(log.path.with_name(log.path.name.removesuffix(".json") + UNDONE_SUFFIX))


def keep_only(log: RunLog, moves: list[tuple[Path, Path]]) -> None:
    """Rewrite a log so it lists only the moves that are still left to undo."""
    _write(log.path, log.folder, log.created, moves, log.created_folders)

"""Command line interface: the `organize` command."""

import argparse
import sys
import textwrap
from pathlib import Path

from . import __version__
from .categories import OTHER, build_lookup
from .config import ConfigError, default_config_path, load_categories
from .duplicates import find_duplicates
from .history import latest_pending_log, list_logs
from .mover import apply_plan
from .planner import Plan, plan_moves
from .undo import undo_run


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="organize",
        description="Sort a messy folder into Images, Documents, Videos and more.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    sort = commands.add_parser(
        "sort",
        help="sort the loose files in a folder (shows the plan unless you add --apply)",
        description="Sort the loose files in FOLDER into category folders. "
        "Without --apply this is a dry run: it only shows what would happen.",
    )
    sort.add_argument("folder", type=Path, metavar="FOLDER", help="the folder to tidy, for example your Downloads folder")
    sort.add_argument("--apply", action="store_true", help="actually move the files")
    sort.add_argument(
        "--by-date",
        action="store_true",
        help="also group files by the month they were last changed, e.g. Images/2026-12/",
    )
    add_config_option(sort)
    sort.set_defaults(handler=cmd_sort)

    categories = commands.add_parser(
        "categories",
        help="list the category folders and the extensions that go in each",
        description="List every category folder and the file extensions sorted into it, "
        "including changes from your config file.",
    )
    add_config_option(categories)
    categories.set_defaults(handler=cmd_categories)

    undo = commands.add_parser(
        "undo",
        help="put back the files from the most recent sort --apply",
        description="Move every file from the most recent `sort --apply` back to where it was. "
        "Run it again to undo the run before that.",
    )
    undo.set_defaults(handler=cmd_undo)

    history = commands.add_parser("history", help="list recent runs and whether they were undone")
    history.add_argument("-n", type=int, default=10, metavar="N", help="how many runs to show (default 10)")
    history.set_defaults(handler=cmd_history)

    dupes = commands.add_parser(
        "dupes",
        help="list files with identical contents (reports only, deletes nothing)",
        description="List groups of files in FOLDER that have exactly the same contents.",
    )
    dupes.add_argument("folder", type=Path, metavar="FOLDER", help="the folder to check")
    dupes.add_argument("-r", "--recursive", action="store_true", help="also look inside subfolders")
    dupes.set_defaults(handler=cmd_dupes)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.handler(args)


# --- commands -----------------------------------------------------------------


def cmd_sort(args: argparse.Namespace) -> int:
    folder = existing_folder(args.folder)
    if folder is None:
        return 1

    loaded = load_categories_for(args)
    if loaded is None:
        return 2
    categories, config_path = loaded
    if config_path:
        print(f"Using categories from {config_path}\n")

    plan = plan_moves(folder, build_lookup(categories), by_date=args.by_date)
    print_plan(plan)
    if not plan.moves:
        print("Nothing to move: this folder is already tidy.")
        return 0

    if not args.apply:
        print(f"Dry run: nothing was moved. Add --apply to move {count(len(plan.moves), 'file')}.")
        return 0

    result = apply_plan(plan)
    for move, reason in result.failed:
        error(f"could not move {move.source.name}: {reason}")
    if result.moved:
        folders = len({m.category for m in result.moved})
        print(f"Moved {count(len(result.moved), 'file')} into {count(folders, 'folder')}.")
        print("Changed your mind? Run: organize undo")
    return 1 if result.failed else 0


def cmd_categories(args: argparse.Namespace) -> int:
    loaded = load_categories_for(args)
    if loaded is None:
        return 2
    categories, config_path = loaded
    print(f"Using categories from {config_path}\n" if config_path else "Built-in categories:\n")

    width = max(len(name) for name in [*categories, OTHER])
    for name in sorted(categories, key=str.casefold):
        extensions = " ".join(categories[name]) or "(none)"
        print(
            textwrap.fill(
                extensions,
                width=79,
                initial_indent=f"{name:<{width}}  ",
                subsequent_indent=" " * (width + 2),
            )
        )
    print(f"{OTHER:<{width}}  anything else")
    return 0


def cmd_undo(args: argparse.Namespace) -> int:
    log = latest_pending_log()
    if log is None:
        print("Nothing to undo.")
        return 0

    result = undo_run(log)
    for problem in result.problems:
        error(problem)
    print(
        f"Put back {count(result.restored, 'file')} in {log.folder} "
        f"(from the run at {log.created:%Y-%m-%d %H:%M})."
    )
    if not result.finished:
        print("Some files were left in place. Fix the problems above and run organize undo again.")
    return 0 if not result.problems else 1


def cmd_history(args: argparse.Namespace) -> int:
    logs = list_logs()[: max(args.n, 0)]
    if not logs:
        print("No runs yet.")
        return 0
    for log in logs:
        status = "undone" if log.undone else "can undo"
        print(f"{log.created:%Y-%m-%d %H:%M}  {count(len(log.moves), 'file'):>9}  {status:<8}  {log.folder}")
    return 0


def cmd_dupes(args: argparse.Namespace) -> int:
    folder = existing_folder(args.folder)
    if folder is None:
        return 1

    groups = find_duplicates(folder, recursive=args.recursive)
    if not groups:
        print("No duplicates found.")
        return 0

    for group in groups:
        print(f"{len(group.paths)} copies of {human_size(group.size)}:")
        for path in group.paths:
            print(f"  {path.relative_to(folder).as_posix()}")
        print()
    total = sum(g.wasted for g in groups)
    print(f"{count(len(groups), 'group')} of duplicates. Keeping one of each would free {human_size(total)}.")
    return 0


# --- helpers ------------------------------------------------------------------


def add_config_option(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--config",
        type=Path,
        metavar="FILE",
        help=f"custom categories in a TOML file (default: {default_config_path()}, if it exists)",
    )


def load_categories_for(args: argparse.Namespace) -> tuple[dict[str, list[str]], Path | None] | None:
    """Categories from --config, else the default config file if there is one, else the built-in ones.

    Returns (categories, config file used or None), or None after printing why a config is bad.
    """
    config_path = args.config or (default_config_path() if default_config_path().is_file() else None)
    try:
        return load_categories(config_path), config_path
    except ConfigError as problem:
        error(str(problem))
        return None


def existing_folder(path: Path) -> Path | None:
    folder = path.expanduser()
    if not folder.is_dir():
        error(f"{folder} is not a folder")
        return None
    return folder.resolve()


def print_plan(plan: Plan) -> None:
    by_category: dict[str, list] = {}
    for move in plan.moves:
        by_category.setdefault(move.category, []).append(move)

    # Alphabetical, with "Other" last.
    for category in sorted(by_category, key=lambda c: (c == OTHER, c.casefold())):
        moves = by_category[category]
        print(f"{category}/ ({len(moves)})")
        for move in moves:
            shown = move.destination.relative_to(plan.folder / category).as_posix()
            if shown == move.source.name:
                print(f"  {move.source.name}")
            else:
                print(f"  {move.source.name}  ->  {shown}")
        print()

    if plan.skipped:
        print(f"Skipped ({len(plan.skipped)})")
        width = max(len(path.name) for path, _ in plan.skipped)
        for path, reason in plan.skipped:
            print(f"  {path.name:<{width}}  {reason}")
        print()


def count(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def human_size(size: int) -> str:
    """1536 -> "1.5 KB"."""
    if size < 1024:
        return f"{size} bytes"
    amount = float(size)
    for unit in ("KB", "MB", "GB"):
        amount /= 1024
        if amount < 1024:
            break
    return f"{amount:.1f} {unit}"


def error(message: str) -> None:
    print(f"organize: error: {message}", file=sys.stderr)

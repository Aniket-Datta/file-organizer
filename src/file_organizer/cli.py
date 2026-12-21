"""Command line interface: the `organize` command."""

import argparse
import sys
from pathlib import Path

from . import __version__
from .categories import DEFAULT_CATEGORIES, OTHER, build_lookup
from .mover import apply_plan
from .planner import Plan, plan_moves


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
    sort.add_argument("folder", type=Path, help="the folder to tidy, for example your Downloads folder")
    sort.add_argument("--apply", action="store_true", help="actually move the files")
    sort.set_defaults(handler=cmd_sort)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.handler(args)


# --- commands -----------------------------------------------------------------


def cmd_sort(args: argparse.Namespace) -> int:
    folder = existing_folder(args.folder)
    if folder is None:
        return 1

    plan = plan_moves(folder, build_lookup(DEFAULT_CATEGORIES))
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


# --- helpers ------------------------------------------------------------------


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


def error(message: str) -> None:
    print(f"organize: error: {message}", file=sys.stderr)

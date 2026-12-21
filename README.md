# file-organizer

[![CI](https://github.com/Aniket-Datta/file-organizer/actions/workflows/ci.yml/badge.svg)](https://github.com/Aniket-Datta/file-organizer/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)
![No dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)
[![MIT license](https://img.shields.io/badge/license-MIT-green)](LICENSE)

A command line tool that tidies a messy folder, like Downloads, by sorting its files into
`Images`, `Documents`, `Videos`, `Audio`, `Archives`, `Code`, `Installers` and `Other`.

It shows you the plan first, never overwrites or deletes anything, and can undo every run.

```text
$ organize sort ~/Downloads
Documents/ (4)
  budget.xlsx
  lecture notes final.pdf
  notes.pdf
  resume.docx

Images/ (3)
  holiday (copy).jpg
  holiday.jpg
  SCREENSHOT.PNG
...
Skipped (3)
  .hidden               hidden
  desktop.ini           system file
  movie.mp4.crdownload  unfinished download

Dry run: nothing was moved. Add --apply to move 15 files.

$ organize sort ~/Downloads --apply
...
Moved 15 files into 8 folders.
Changed your mind? Run: organize undo
```

## Safety rules

1. **Never delete anything.** Files are only moved.
2. **Dry run by default.** Nothing moves until you add `--apply`.
3. **Never overwrite.** If `report.pdf` already exists, the new one becomes `report (1).pdf`.
4. **Skip what isn't finished or meant to be seen:** downloads in progress (`.crdownload`, `.part`, ...), hidden files and system files like `desktop.ini`.
5. **Only loose files.** Folders and everything inside them are left alone, so running it twice is harmless.
6. **Every run is logged,** so `organize undo` can put everything back.

## Install

Needs Python 3.11 or newer. No other packages.

```bash
pipx install git+https://github.com/Aniket-Datta/file-organizer.git
# or
pip install git+https://github.com/Aniket-Datta/file-organizer.git
```

## Usage

| Command | What it does |
|---|---|
| `organize sort FOLDER` | Show what would be moved where (dry run). |
| `organize sort FOLDER --apply` | Move the files. |
| `organize sort FOLDER --by-date` | Also group by month, e.g. `Images/2026-12/photo.jpg`. |
| `organize sort FOLDER --config FILE` | Use custom categories (see below). |
| `organize categories [--config FILE]` | List every category folder and the extensions that go in it. |
| `organize undo` | Put back the files from the latest `--apply`. Run it again to go further back. |
| `organize history` | List recent runs and whether they were undone. |
| `organize dupes FOLDER [-r]` | List files with identical contents (`-r` includes subfolders). Reports only. |

`organize --help` and `organize COMMAND --help` explain every option.

### Undo

Every `--apply` writes a small JSON log of what moved where, and which folders it created.
`organize undo` reads the latest one and moves each file back, newest move first. It is careful too:

- If a new file now sits where an old one needs to go back, that file is left in place and reported. Fix it and run `organize undo` again.
- Category folders are removed only if they're empty, so files added later are never lost.

Logs live in `%LOCALAPPDATA%\file-organizer\logs` on Windows,
`~/Library/Application Support/file-organizer/logs` on macOS and
`~/.local/state/file-organizer/logs` on Linux. Set `FILE_ORGANIZER_HOME` to use another folder.

### Custom categories

Create a `config.toml` and pass it with `--config`, or put it next to the logs folder
(`%LOCALAPPDATA%\file-organizer\config.toml` on Windows) to use it every time:

```toml
[categories]
Books = [".epub", ".mobi"]   # a new category
Images = [".psd"]            # extra extensions for an existing one
```

Extensions you list are added to that category and taken out of any other one,
so `.epub` above moves from Documents to Books.
Run `organize categories` to check the result.

## How it works

The tool is split so that deciding and doing are separate steps:

```text
cli.py ─► planner.py ─► (prints the plan)          dry run
                     └► mover.py ─► history.py      --apply: move, then log
cli.py ─► undo.py ◄── history.py                    undo: read the log, move back
```

- **`planner.py`** looks at the folder and returns a list of moves. It never touches the disk,
  so the dry run shows exactly what `--apply` will do.
- **`mover.py`** carries out a plan. A file that can't be moved (for example, it's open in another program)
  is reported and the rest still move. The log is saved even if you press Ctrl+C halfway.
- **`categories.py`** maps extensions to folders, including two-part ones like `.tar.gz`.
- **`filters.py`** decides what to skip.
- **`duplicates.py`** groups files by size first (cheap), and only hashes files whose sizes match, with SHA-256.

## Try it safely

```bash
python scripts/make_sandbox.py      # creates ./sandbox with fake files
organize sort sandbox
organize sort sandbox --apply
organize dupes sandbox -r
organize undo
```

## Development

```bash
git clone https://github.com/Aniket-Datta/file-organizer.git
cd file-organizer
python -m venv .venv
.venv\Scripts\activate          # Windows; on macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

The tests use temporary folders, so they never touch your real files.
CI runs them on Windows and Linux with Python 3.11 and 3.14.

```text
src/file_organizer/
  cli.py          the organize command
  planner.py      what to move where (no disk changes)
  mover.py        does the moves
  history.py      run logs
  undo.py         reverses a run
  categories.py   extension -> category
  filters.py      what to skip
  duplicates.py   finds identical files
  config.py       custom categories from TOML
tests/            pytest tests, one file per module
scripts/          make_sandbox.py
```

## License

[MIT](LICENSE)

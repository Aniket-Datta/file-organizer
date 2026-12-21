"""Create a messy folder of fake files to try organize on safely.

    python scripts/make_sandbox.py            # creates ./sandbox
    python scripts/make_sandbox.py my-folder  # or anywhere you like

Then: organize sort sandbox, organize sort sandbox --apply, organize undo.
"""

import os
import sys
from datetime import datetime
from pathlib import Path

FILES = {
    "holiday.jpg": b"pretend this is a photo",
    "holiday (copy).jpg": b"pretend this is a photo",  # duplicate of holiday.jpg
    "SCREENSHOT.PNG": b"screenshot",
    "notes.pdf": b"lecture notes",
    "resume.docx": b"my resume",
    "budget.xlsx": b"numbers",
    "song.mp3": b"la la la",
    "clip.mp4": b"a short video",
    "project.zip": b"zipped project",
    "backup.tar.gz": b"backup",
    "script.py": b"print('hello')\n",
    "setup.exe": b"installer",
    "README": b"no extension",
    "weird.xyz": b"unknown type",
    "lecture notes final.pdf": b"lecture notes",  # duplicate of notes.pdf
    # These should be skipped:
    ".hidden": b"hidden file",
    "movie.mp4.crdownload": b"still downloading",
    "desktop.ini": b"[.ShellClassInfo]",
}

# Folders are never touched, including what's inside them.
FOLDER_FILES = {"old_stuff/keep me here.txt": b"inside a folder"}

# Some files get an older "last modified" date, to try --by-date.
OLD_FILES = {"budget.xlsx": (2025, 3), "song.mp3": (2025, 11)}


def main() -> None:
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else "sandbox")
    if folder.exists() and any(folder.iterdir()):
        sys.exit(f"{folder} already exists and isn't empty: pick another name or delete it first.")

    for name, data in (FILES | FOLDER_FILES).items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    for name, (year, month) in OLD_FILES.items():
        stamp = datetime(year, month, 15).timestamp()
        os.utime(folder / name, (stamp, stamp))

    print(f"Created {len(FILES) + len(FOLDER_FILES)} files in {folder.resolve()}")
    print(f"Next: organize sort {folder}")


if __name__ == "__main__":
    main()

import os
import sys

import pytest

from file_organizer.filters import is_hidden, skip_reason


@pytest.mark.parametrize(
    ("name", "reason"),
    [
        ("photo.jpg", None),
        (".hidden", "hidden"),
        (".config.json", "hidden"),
        ("movie.mp4.crdownload", "unfinished download"),
        ("big.iso.part", "unfinished download"),
        ("installer.TMP", "unfinished download"),
        ("desktop.ini", "system file"),
        ("Thumbs.db", "system file"),
        (".DS_Store", "system file"),
    ],
)
def test_skip_reason(make_files, name, reason):
    folder = make_files(name)
    assert skip_reason(folder / name) == reason


def test_folders_are_not_files(make_files):
    folder = make_files("old_stuff/inside.txt")
    assert skip_reason(folder / "old_stuff") == "not a file"


@pytest.mark.skipif(not hasattr(os, "symlink"), reason="needs symlinks")
def test_links_are_skipped(make_files):
    folder = make_files("real.txt")
    try:
        (folder / "link.txt").symlink_to(folder / "real.txt")
    except OSError:
        pytest.skip("creating symlinks is not allowed here")
    assert skip_reason(folder / "link.txt") == "link"


@pytest.mark.skipif(sys.platform != "win32", reason="Windows hidden attribute")
def test_windows_hidden_attribute(make_files):
    import ctypes

    folder = make_files("secret.txt")
    FILE_ATTRIBUTE_HIDDEN = 0x2
    assert ctypes.windll.kernel32.SetFileAttributesW(str(folder / "secret.txt"), FILE_ATTRIBUTE_HIDDEN)
    assert is_hidden(folder / "secret.txt")
    assert skip_reason(folder / "secret.txt") == "hidden"

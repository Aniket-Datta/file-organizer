from pathlib import Path

import pytest

from file_organizer.categories import (
    DEFAULT_CATEGORIES,
    OTHER,
    build_lookup,
    categorize,
    get_extension,
    split_name,
)

LOOKUP = build_lookup(DEFAULT_CATEGORIES)


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("photo.jpg", ("photo", ".jpg")),
        ("PHOTO.JPG", ("PHOTO", ".JPG")),
        ("backup.tar.gz", ("backup", ".tar.gz")),
        ("my.report.v2.pdf", ("my.report.v2", ".pdf")),
        ("README", ("README", "")),
        (".bashrc", (".bashrc", "")),
        (".config.json", (".config", ".json")),
        ("version 1.2 notes", ("version 1.2 notes", "")),
        ("trailing.", ("trailing.", "")),
        (".tar.gz", (".tar", ".gz")),
    ],
)
def test_split_name(name, expected):
    assert split_name(name) == expected


def test_extension_is_lowercase():
    assert get_extension(Path("Holiday.JPEG")) == ".jpeg"


@pytest.mark.parametrize(
    ("name", "category"),
    [
        ("photo.jpg", "Images"),
        ("PHOTO2.JPG", "Images"),
        ("notes.pdf", "Documents"),
        ("song.mp3", "Audio"),
        ("clip.mp4", "Videos"),
        ("backup.tar.gz", "Archives"),
        ("data.tar.zst", OTHER),
        ("logs.tar.xz", "Archives"),
        ("script.py", "Code"),
        ("setup.exe", "Installers"),
        ("audiobook.m4b", "Audio"),
        ("concert.MPEG", "Videos"),
        ("App.kt", "Code"),
        ("main.swift", "Code"),
        ("weird.xyz", OTHER),
        ("README", OTHER),
    ],
)
def test_categorize(name, category):
    assert categorize(Path(name), LOOKUP) == category


def test_unknown_two_part_extension_falls_back_to_its_last_part():
    lookup = build_lookup({"Archives": [".gz"]})
    assert categorize(Path("weird.foo.gz"), lookup) == "Archives"
    assert categorize(Path("data.tar.gz"), lookup) == "Archives"


def test_every_default_extension_is_lowercase_and_listed_once():
    seen = [ext for exts in DEFAULT_CATEGORIES.values() for ext in exts]
    assert all(ext == ext.lower() and ext.startswith(".") for ext in seen)
    assert len(seen) == len(set(seen))

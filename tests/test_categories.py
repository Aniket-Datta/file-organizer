from pathlib import Path

import pytest

from file_organizer.categories import get_extension, split_name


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

import hashlib

import pytest

from file_organizer.cli import human_size, main
from file_organizer.duplicates import file_hash, find_duplicates


def names(groups):
    return [[p.name for p in g.paths] for g in groups]


def test_finds_files_with_identical_contents(make_files):
    folder = make_files(
        content={
            "photo.jpg": b"same picture",
            "photo (1).jpg": b"same picture",
            "copy of photo.jpg": b"same picture",
            "other.jpg": b"different!!!",  # Same size, different contents.
            "notes.pdf": b"notes",
        }
    )
    groups = find_duplicates(folder)
    assert names(groups) == [["copy of photo.jpg", "photo (1).jpg", "photo.jpg"]]
    assert groups[0].size == len(b"same picture")
    assert groups[0].wasted == 2 * len(b"same picture")


def test_empty_hidden_and_unfinished_files_are_ignored(make_files):
    folder = make_files(
        "empty1.txt", "empty2.txt",
        content={".hidden": b"x", "seen.txt": b"x", "movie.part": b"y", "movie.mp4": b"y"},
    )
    assert find_duplicates(folder) == []


def test_subfolders_only_with_recursive(make_files):
    folder = make_files(content={"a.txt": b"hello", "Documents/a.txt": b"hello"})
    assert find_duplicates(folder) == []
    assert names(find_duplicates(folder, recursive=True)) == [["a.txt", "a.txt"]]


def test_biggest_savings_come_first(make_files):
    folder = make_files(
        content={"s1": b"ab", "s2": b"ab", "b1": b"abcdef", "b2": b"abcdef"}
    )
    assert names(find_duplicates(folder)) == [["b1", "b2"], ["s1", "s2"]]


def test_hash_matches_sha256(make_files):
    folder = make_files(content={"a.bin": b"abc" * 100_000})
    assert file_hash(folder / "a.bin") == hashlib.sha256(b"abc" * 100_000).hexdigest()


@pytest.mark.parametrize(
    ("size", "text"),
    [(0, "0 bytes"), (1023, "1023 bytes"), (1536, "1.5 KB"), (5 * 1024**2, "5.0 MB"), (3 * 1024**4, "3072.0 GB")],
)
def test_human_size(size, text):
    assert human_size(size) == text


def test_dupes_command(make_files, capsys):
    folder = make_files(content={"a.jpg": b"x" * 2048, "Images/b.jpg": b"x" * 2048})
    assert main(["dupes", str(folder)]) == 0
    assert "No duplicates found." in capsys.readouterr().out

    assert main(["dupes", str(folder), "--recursive"]) == 0
    out = capsys.readouterr().out
    assert "2 copies of 2.0 KB:" in out
    assert "  Images/b.jpg" in out
    assert "1 group of duplicates. Keeping one of each would free 2.0 KB." in out
    assert (folder / "a.jpg").exists() and (folder / "Images" / "b.jpg").exists()

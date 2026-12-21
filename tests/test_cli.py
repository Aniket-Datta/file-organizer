import re

import pytest

from file_organizer import __version__
from file_organizer.cli import main


def test_version(capsys):
    with pytest.raises(SystemExit) as exit_info:
        main(["--version"])
    assert exit_info.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_a_command_is_required(capsys):
    with pytest.raises(SystemExit) as exit_info:
        main([])
    assert exit_info.value.code == 2


def test_sort_is_a_dry_run_by_default(make_files, capsys):
    folder = make_files("photo.jpg", "notes.pdf", "Documents/notes.pdf", ".hidden")
    assert main(["sort", str(folder)]) == 0
    out = capsys.readouterr().out

    assert "Images/ (1)" in out
    assert "notes.pdf  ->  notes (1).pdf" in out
    assert ".hidden" in out and "hidden" in out
    assert "Dry run: nothing was moved. Add --apply to move 2 files." in out
    assert (folder / "photo.jpg").exists()
    assert not (folder / "Images").exists()


def test_sort_apply_moves_the_files(make_files, capsys):
    folder = make_files("photo.jpg", "notes.pdf", "song.mp3")
    assert main(["sort", str(folder), "--apply"]) == 0
    out = capsys.readouterr().out

    assert "Moved 3 files into 3 folders." in out
    assert "organize undo" in out
    assert (folder / "Images" / "photo.jpg").exists()
    assert (folder / "Audio" / "song.mp3").exists()


def test_sort_by_date_shows_the_month_folder(make_files, capsys):
    folder = make_files("photo.jpg")
    assert main(["sort", str(folder), "--by-date"]) == 0
    assert re.search(r"photo\.jpg  ->  \d{4}-\d{2}/photo\.jpg", capsys.readouterr().out)


def test_sort_reports_a_tidy_folder(make_files, capsys):
    folder = make_files("Images/photo.jpg")
    assert main(["sort", str(folder)]) == 0
    assert "already tidy" in capsys.readouterr().out


def test_sort_rejects_a_missing_folder(tmp_path, capsys):
    assert main(["sort", str(tmp_path / "nope")]) == 1
    assert "is not a folder" in capsys.readouterr().err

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


def test_categories_lists_the_built_in_categories(capsys):
    assert main(["categories"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("Built-in categories:")
    assert re.search(r"^Images\s+\.jpg \.jpeg", out, re.MULTILINE)
    assert re.search(r"^Other\s+anything else$", out, re.MULTILINE)
    # Alphabetical, with Other last.
    names = [line.split()[0] for line in out.splitlines()[2:] if line and not line.startswith(" ")]
    assert names == sorted(names[:-1], key=str.casefold) + ["Other"]


def test_categories_include_changes_from_a_config(tmp_path, capsys):
    config = tmp_path / "config.toml"
    config.write_text('[categories]\nBooks = [".epub", ".mobi"]', encoding="utf-8")
    assert main(["categories", "--config", str(config)]) == 0
    out = capsys.readouterr().out
    assert f"Using categories from {config}" in out
    assert re.search(r"^Books\s+\.epub \.mobi$", out, re.MULTILINE)
    assert ".epub" not in out.split("Documents", 1)[1].split("\n", 1)[0]


def test_categories_stops_on_a_bad_config(tmp_path, capsys):
    config = tmp_path / "config.toml"
    config.write_text('[categories]\nBooks = ["epub"]', encoding="utf-8")
    assert main(["categories", "--config", str(config)]) == 2
    assert "is not an extension" in capsys.readouterr().err


def test_sort_reports_a_tidy_folder(make_files, capsys):
    folder = make_files("Images/photo.jpg")
    assert main(["sort", str(folder)]) == 0
    assert "already tidy" in capsys.readouterr().out


def test_sort_rejects_a_missing_folder(tmp_path, capsys):
    assert main(["sort", str(tmp_path / "nope")]) == 1
    assert "is not a folder" in capsys.readouterr().err

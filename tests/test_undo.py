from file_organizer.categories import DEFAULT_CATEGORIES, build_lookup
from file_organizer.cli import main
from file_organizer.history import latest_pending_log, list_logs
from file_organizer.mover import apply_plan
from file_organizer.planner import plan_moves
from file_organizer.undo import undo_run

LOOKUP = build_lookup(DEFAULT_CATEGORIES)


def snapshot(folder):
    """Every file and folder under folder, with file contents."""
    return {
        p.relative_to(folder).as_posix(): (p.read_bytes() if p.is_file() else None)
        for p in sorted(folder.rglob("*"))
    }


def sort(folder):
    return apply_plan(plan_moves(folder, LOOKUP))


def test_undo_puts_everything_back_exactly(make_files):
    folder = make_files(
        "photo.jpg", "README", "Documents/kept.pdf",
        content={"notes.pdf": b"notes", "song.mp3": b"la la"},
    )
    before = snapshot(folder)
    sort(folder)
    assert snapshot(folder) != before

    result = undo_run(latest_pending_log())

    assert result.restored == 4 and result.problems == [] and result.finished
    # Same files, same contents. Images/, Audio/ and Other/ are gone; Documents/ was already there.
    assert snapshot(folder) == before
    assert latest_pending_log() is None
    assert list_logs()[0].undone


def test_undo_removes_the_month_folders_it_created(make_files):
    folder = make_files("photo.jpg")
    before = snapshot(folder)
    apply_plan(plan_moves(folder, LOOKUP, by_date=True))
    assert len(list((folder / "Images").iterdir())) == 1  # Images/<YYYY-MM>/

    undo_run(latest_pending_log())

    assert snapshot(folder) == before


def test_undo_goes_back_one_run_at_a_time(make_files):
    folder = make_files("first.jpg")
    sort(folder)
    (folder / "second.pdf").write_bytes(b"")
    sort(folder)

    undo_run(latest_pending_log())
    assert (folder / "second.pdf").exists()
    assert (folder / "Images" / "first.jpg").exists()

    undo_run(latest_pending_log())
    assert (folder / "first.jpg").exists()
    assert not (folder / "Images").exists()


def test_undo_never_overwrites_a_new_file_and_can_be_retried(make_files):
    folder = make_files(content={"photo.jpg": b"old photo"})
    sort(folder)
    (folder / "photo.jpg").write_bytes(b"new photo")  # A new download with the same name.

    result = undo_run(latest_pending_log())

    assert not result.finished and result.restored == 0
    assert "already at" in result.problems[0]
    assert (folder / "photo.jpg").read_bytes() == b"new photo"
    assert (folder / "Images" / "photo.jpg").read_bytes() == b"old photo"

    (folder / "photo.jpg").unlink()
    retry = undo_run(latest_pending_log())
    assert retry.finished and retry.restored == 1
    assert (folder / "photo.jpg").read_bytes() == b"old photo"


def test_undo_reports_files_that_were_deleted_since(make_files):
    folder = make_files("photo.jpg", "notes.pdf")
    sort(folder)
    (folder / "Images" / "photo.jpg").unlink()

    result = undo_run(latest_pending_log())

    assert result.restored == 1 and result.finished
    assert "no longer exists" in result.problems[0]
    assert (folder / "notes.pdf").exists()


def test_undo_keeps_category_folders_that_are_not_empty(make_files):
    folder = make_files("photo.jpg")
    sort(folder)
    (folder / "Images" / "added later.jpg").write_bytes(b"")

    undo_run(latest_pending_log())

    assert (folder / "photo.jpg").exists()
    assert (folder / "Images" / "added later.jpg").exists()


def test_undo_and_history_commands(make_files, capsys):
    folder = make_files("photo.jpg", "notes.pdf")
    assert main(["undo"]) == 0
    assert "Nothing to undo." in capsys.readouterr().out
    assert main(["history"]) == 0
    assert "No runs yet." in capsys.readouterr().out

    main(["sort", str(folder), "--apply"])
    capsys.readouterr()
    assert main(["history"]) == 0
    assert "2 files  can undo" in capsys.readouterr().out

    assert main(["undo"]) == 0
    assert "Put back 2 files in" in capsys.readouterr().out
    assert (folder / "photo.jpg").exists()

    main(["history"])
    assert "2 files  undone" in capsys.readouterr().out


def test_undo_command_exits_with_1_when_something_was_left(make_files, capsys):
    folder = make_files("photo.jpg")
    main(["sort", str(folder), "--apply"])
    (folder / "photo.jpg").write_bytes(b"new")
    capsys.readouterr()

    assert main(["undo"]) == 1
    captured = capsys.readouterr()
    assert "already at" in captured.err
    assert "run organize undo again" in captured.out

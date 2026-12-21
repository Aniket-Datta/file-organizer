from file_organizer.categories import DEFAULT_CATEGORIES, build_lookup
from file_organizer.history import list_logs
from file_organizer.mover import apply_plan
from file_organizer.planner import plan_moves

LOOKUP = build_lookup(DEFAULT_CATEGORIES)


def test_moves_files_into_their_folders(make_files):
    folder = make_files("photo.jpg", content={"notes.pdf": b"my notes"})
    result = apply_plan(plan_moves(folder, LOOKUP))

    assert len(result.moved) == 2 and result.failed == []
    assert (folder / "Images" / "photo.jpg").exists()
    assert (folder / "Documents" / "notes.pdf").read_bytes() == b"my notes"
    assert not (folder / "photo.jpg").exists()


def test_each_run_is_logged_for_undo(make_files):
    folder = make_files("photo.jpg", "Documents/old.pdf", "notes.pdf")
    result = apply_plan(plan_moves(folder, LOOKUP))

    [log] = list_logs()
    assert log.path == result.log_path
    assert log.folder == folder
    assert log.moves == [
        (folder / "notes.pdf", folder / "Documents" / "notes.pdf"),
        (folder / "photo.jpg", folder / "Images" / "photo.jpg"),
    ]
    # Documents/ already existed, so only Images/ was created by this run.
    assert log.created_folders == [folder / "Images"]


def test_never_overwrites_a_file_that_appears_after_planning(make_files):
    folder = make_files(content={"photo.jpg": b"new"})
    plan = plan_moves(folder, LOOKUP)
    (folder / "Images").mkdir()
    (folder / "Images" / "photo.jpg").write_bytes(b"old")

    result = apply_plan(plan)

    assert (folder / "Images" / "photo.jpg").read_bytes() == b"old"
    assert (folder / "Images" / "photo (1).jpg").read_bytes() == b"new"
    assert result.moved[0].destination.name == "photo (1).jpg"


def test_a_file_that_cannot_be_moved_is_reported_and_the_rest_still_move(make_files):
    folder = make_files("gone.pdf", "photo.jpg")
    plan = plan_moves(folder, LOOKUP)
    (folder / "gone.pdf").unlink()  # Disappears between planning and moving.

    result = apply_plan(plan)

    assert [m.source.name for m in result.moved] == ["photo.jpg"]
    assert [m.source.name for m, _ in result.failed] == ["gone.pdf"]
    assert (folder / "Images" / "photo.jpg").exists()


def test_no_log_and_no_empty_folders_when_nothing_moved(make_files):
    folder = make_files("gone.pdf")
    plan = plan_moves(folder, LOOKUP)
    (folder / "gone.pdf").unlink()

    result = apply_plan(plan)

    assert result.log_path is None
    assert list_logs() == []
    assert not (folder / "Documents").exists()

import os
from datetime import datetime

from file_organizer.categories import DEFAULT_CATEGORIES, build_lookup
from file_organizer.planner import plan_moves, unique_destination

LOOKUP = build_lookup(DEFAULT_CATEGORIES)


def relative(plan):
    return {m.source.name: m.destination.relative_to(plan.folder).as_posix() for m in plan.moves}


def test_plans_a_move_for_each_loose_file(make_files):
    folder = make_files("photo.jpg", "PHOTO2.JPG", "notes.pdf", "weird.xyz", "README")
    plan = plan_moves(folder, LOOKUP)
    assert relative(plan) == {
        "notes.pdf": "Documents/notes.pdf",
        "photo.jpg": "Images/photo.jpg",
        "PHOTO2.JPG": "Images/PHOTO2.JPG",
        "README": "Other/README",
        "weird.xyz": "Other/weird.xyz",
    }
    assert plan.skipped == []


def test_planning_does_not_touch_the_disk(make_files):
    folder = make_files("photo.jpg", "notes.pdf")
    before = sorted(p.name for p in folder.iterdir())
    plan_moves(folder, LOOKUP)
    assert sorted(p.name for p in folder.iterdir()) == before


def test_folders_and_their_contents_are_left_alone(make_files):
    folder = make_files("old_stuff/photo.jpg", "Images/already.jpg", "new.jpg")
    plan = plan_moves(folder, LOOKUP)
    assert relative(plan) == {"new.jpg": "Images/new.jpg"}


def test_skipped_files_are_reported_with_a_reason(make_files):
    folder = make_files(".hidden", "movie.crdownload", "desktop.ini", "song.mp3")
    plan = plan_moves(folder, LOOKUP)
    assert relative(plan) == {"song.mp3": "Audio/song.mp3"}
    assert {(p.name, why) for p, why in plan.skipped} == {
        (".hidden", "hidden"),
        ("movie.crdownload", "unfinished download"),
        ("desktop.ini", "system file"),
    }


def test_never_plans_to_overwrite_an_existing_file(make_files):
    folder = make_files("report.pdf", "Documents/report.pdf", "Documents/report (1).pdf")
    plan = plan_moves(folder, LOOKUP)
    assert relative(plan) == {"report.pdf": "Documents/report (2).pdf"}


def test_two_planned_moves_never_share_a_destination(tmp_path):
    folder = tmp_path / "f"
    target = folder / "Images" / "a.jpg"
    first = unique_destination(target, set())
    second = unique_destination(target, {str(first).casefold()})
    assert first.name == "a.jpg"
    assert second.name == "a (1).jpg"


def test_numbering_keeps_two_part_extensions_together(make_files):
    folder = make_files("backup.tar.gz", "Archives/backup.tar.gz")
    plan = plan_moves(folder, LOOKUP)
    assert relative(plan) == {"backup.tar.gz": "Archives/backup (1).tar.gz"}


def test_a_file_named_like_a_category_folder_is_skipped(make_files):
    folder = make_files("Other", "weird.xyz")
    plan = plan_moves(folder, LOOKUP)
    assert plan.moves == []
    assert {p.name for p, _ in plan.skipped} == {"Other", "weird.xyz"}


def set_modified(path, year, month):
    stamp = datetime(year, month, 15, 12, 0).timestamp()
    os.utime(path, (stamp, stamp))


def test_by_date_groups_files_by_month_inside_each_category(make_files):
    folder = make_files("old.jpg", "new.jpg", "new.pdf")
    set_modified(folder / "old.jpg", 2024, 3)
    set_modified(folder / "new.jpg", 2026, 12)
    set_modified(folder / "new.pdf", 2026, 12)

    plan = plan_moves(folder, LOOKUP, by_date=True)

    assert relative(plan) == {
        "old.jpg": "Images/2024-03/old.jpg",
        "new.jpg": "Images/2026-12/new.jpg",
        "new.pdf": "Documents/2026-12/new.pdf",
    }


def test_running_twice_plans_nothing_new(make_files):
    folder = make_files("Images/photo.jpg", "Documents/notes.pdf")
    assert plan_moves(folder, LOOKUP).moves == []

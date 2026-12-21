from file_organizer.categories import DEFAULT_CATEGORIES, build_lookup
from file_organizer.planner import plan_moves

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


def test_running_twice_plans_nothing_new(make_files):
    folder = make_files("Images/photo.jpg", "Documents/notes.pdf")
    assert plan_moves(folder, LOOKUP).moves == []

import pytest

from file_organizer.categories import DEFAULT_CATEGORIES
from file_organizer.cli import main
from file_organizer.config import ConfigError, default_config_path, load_categories


def write_config(tmp_path, text):
    path = tmp_path / "config.toml"
    path.write_text(text, encoding="utf-8")
    return path


def test_no_config_means_the_defaults():
    assert load_categories(None) == DEFAULT_CATEGORIES


def test_defaults_are_not_changed_by_a_config(tmp_path):
    before = {k: list(v) for k, v in DEFAULT_CATEGORIES.items()}
    load_categories(write_config(tmp_path, '[categories]\nBooks = [".epub"]'))
    assert DEFAULT_CATEGORIES == before


def test_adds_a_category_and_moves_extensions_into_it(tmp_path):
    path = write_config(
        tmp_path,
        """
        [categories]
        Books = [".EPUB", ".mobi"]
        Images = [".psd"]
        """,
    )
    categories = load_categories(path)
    assert categories["Books"] == [".epub", ".mobi"]
    assert ".epub" not in categories["Documents"]
    assert ".psd" in categories["Images"] and ".jpg" in categories["Images"]


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ('[categories]\nBooks = ".epub"', "must be a list"),
        ('[categories]\nBooks = ["epub"]', "is not an extension"),
        ('[categories]\nBooks = [".e pub"]', "is not an extension"),
        ('[categories]\n"Bad/Name" = [".x"]', "can't be used as a folder name"),
        ('[categories]\n".." = [".x"]', "can't be used as a folder name"),
        ("categories = 5", "must be a table"),
        ("[categories\n", "is not valid TOML"),
    ],
)
def test_bad_configs_are_explained(tmp_path, text, message):
    with pytest.raises(ConfigError, match=message):
        load_categories(write_config(tmp_path, text))


def test_missing_config_file(tmp_path):
    with pytest.raises(ConfigError, match="not found"):
        load_categories(tmp_path / "nope.toml")


def test_sort_uses_the_config(make_files, tmp_path, capsys):
    folder = make_files("novel.epub")
    path = write_config(tmp_path, '[categories]\nBooks = [".epub"]')
    assert main(["sort", str(folder), "--config", str(path), "--apply"]) == 0
    assert f"Using categories from {path}" in capsys.readouterr().out
    assert (folder / "Books" / "novel.epub").exists()


def test_sort_picks_up_the_default_config_file(make_files, capsys):
    folder = make_files("novel.epub")
    default_config_path().parent.mkdir(parents=True, exist_ok=True)
    default_config_path().write_text('[categories]\nBooks = [".epub"]', encoding="utf-8")
    main(["sort", str(folder)])
    assert "Books/ (1)" in capsys.readouterr().out


def test_sort_stops_on_a_bad_config(make_files, tmp_path, capsys):
    folder = make_files("photo.jpg")
    path = write_config(tmp_path, '[categories]\nBooks = ["epub"]')
    assert main(["sort", str(folder), "--config", str(path), "--apply"]) == 2
    assert "is not an extension" in capsys.readouterr().err
    assert (folder / "photo.jpg").exists()

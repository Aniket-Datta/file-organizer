from pathlib import Path

import pytest


@pytest.fixture
def make_files(tmp_path):
    """Create files in a fresh folder: make_files("a.jpg", "b.pdf", content={"c.txt": b"hi"})."""

    def make(*names: str, content: dict[str, bytes] | None = None) -> Path:
        folder = tmp_path / "downloads"
        folder.mkdir(exist_ok=True)
        for name in names:
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            (folder / name).write_bytes(b"")
        for name, data in (content or {}).items():
            (folder / name).write_bytes(data)
        return folder

    return make


@pytest.fixture(autouse=True)
def isolated_state(tmp_path, monkeypatch):
    """Keep undo logs out of the real user folders during tests."""
    state = tmp_path / "state"
    monkeypatch.setenv("FILE_ORGANIZER_HOME", str(state))
    return state

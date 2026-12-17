from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pytest

from deeppresenter.utils.mineru_api import _extract_zip_bytes
from deeppresenter.utils.workspace import workspace_path


def archive(*names: str) -> bytes:
    content = BytesIO()
    with ZipFile(content, "w") as result:
        for name in names:
            result.writestr(name, "sample")
    return content.getvalue()


def test_workspace_paths(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = tmp_path / "workspace"
    root.mkdir()
    monkeypatch.setenv("WORKSPACE", str(root))
    (root / "link").symlink_to(tmp_path, target_is_directory=True)
    assert workspace_path("images/file") == root / "images/file"
    assert workspace_path(str(root / "file")) == root / "file"
    for path in ("../other", "link/file", str(tmp_path / "other")):
        with pytest.raises(ValueError):
            workspace_path(path)


@pytest.mark.parametrize(
    "name", ["../file", "/file", "folder/../file", "C:/file", r"folder\file"]
)
def test_invalid_member(tmp_path: Path, name: str) -> None:
    with pytest.raises(ValueError):
        _extract_zip_bytes(archive(name), str(tmp_path))
    assert not list(tmp_path.iterdir())


def test_archive_preflight(tmp_path: Path) -> None:
    root = tmp_path / "output"
    root.mkdir()
    (root / "link").symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(ValueError):
        _extract_zip_bytes(archive("first.md", "link/file"), str(root))
    assert not (root / "first.md").exists()
    assert not (tmp_path / "file").exists()


def test_duplicate_names(tmp_path: Path) -> None:
    with pytest.raises(FileExistsError):
        _extract_zip_bytes(archive("file.md", "./file.md"), str(tmp_path))
    assert not list(tmp_path.iterdir())


def test_preserve_files(tmp_path: Path) -> None:
    _extract_zip_bytes(archive("doc/first.md", "doc/images/chart.png"), str(tmp_path))
    assert (tmp_path / "images/chart.png").read_text() == "sample"
    existing = tmp_path / "first.md"
    existing.write_text("original")
    with pytest.raises(FileExistsError):
        _extract_zip_bytes(archive("first.md"), str(tmp_path))
    assert existing.read_text() == "original"

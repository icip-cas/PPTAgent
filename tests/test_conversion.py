from pathlib import Path

import pytest

from deeppresenter.tools import any2markdown


@pytest.mark.asyncio
@pytest.mark.parametrize("count", [0, 1, 2])
async def test_mineru_documents(tmp_path, monkeypatch, count):
    monkeypatch.setenv("WORKSPACE", str(tmp_path))
    monkeypatch.setattr(any2markdown, "MINERU_API_KEY", None)
    monkeypatch.setattr(any2markdown, "MINERU_API_URL", "mock")
    (tmp_path / "report.pdf").touch()
    output = tmp_path / "result"

    async def parse(source, destination, url):
        for index in range(count):
            (Path(destination) / f"page{index}.md").write_text(str(index))
        (Path(destination) / "metadata.json").write_text("{}")

    monkeypatch.setattr(any2markdown, "parse_pdf_offline", parse)
    convert = any2markdown.convert_to_markdown.fn
    if count == 1:
        result = await convert("report.pdf", "result")
        assert Path(result["markdown_file"]) == output / "report.md"
        assert (output / "report.md").read_text() == "0"
    else:
        with pytest.raises(ValueError, match="exactly one"):
            await convert("report.pdf", "result")
        assert not (output / "report.md").exists()
        for index in range(count):
            assert (output / f"page{index}.md").read_text() == str(index)
    assert (output / "metadata.json").read_text() == "{}"


@pytest.mark.asyncio
async def test_pptx_output_relative_to_caller(tmp_path, monkeypatch):
    from unittest.mock import AsyncMock

    from deeppresenter.utils import webview

    monkeypatch.chdir(tmp_path)
    source = tmp_path / "slide.html"
    source.write_text("<h1>Example</h1>")
    process = AsyncMock(returncode=0)
    process.communicate.return_value = (b"", b"")
    launch = AsyncMock(return_value=process)
    monkeypatch.setattr(webview.asyncio, "create_subprocess_exec", launch)
    await webview.convert_html_to_pptx(source, "out/deck.pptx")
    args = launch.await_args.args
    assert args[args.index("--output") + 1] == str(tmp_path / "out/deck.pptx")
    assert (tmp_path / "out").is_dir()

import os
from zipfile import ZipFile

import pytest
from pypdf import PdfReader

from deeppresenter.utils.webview import PlaywrightConverter, convert_html_to_pptx


@pytest.mark.skipif(
    not os.getenv("DEEPPRESENTER_CHROMIUM"), reason="requires the host image browser"
)
@pytest.mark.asyncio
async def test_container_export(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    source = tmp_path / "slide.html"
    source.write_text(
        '<html><body style="width:1280px;height:720px;margin:0">'
        "<h1>Export 263</h1></body></html>"
    )
    pdf = tmp_path / "preview.pdf"
    try:
        async with PlaywrightConverter() as converter:
            await converter.convert_to_pdf([source], pdf, "16:9")
        assert "263" in PdfReader(pdf).pages[0].extract_text()
        assert any(image.stat().st_size for image in tmp_path.rglob("*.jpg"))
    finally:
        await PlaywrightConverter.shutdown()
    await convert_html_to_pptx(source, "out.pptx")
    with ZipFile("out.pptx") as deck:
        assert b"Export 263" in deck.read("ppt/slides/slide1.xml")

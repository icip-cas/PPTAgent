import os
from pathlib import Path
from zipfile import ZipFile

import pytest
from pypdf import PdfReader

from deeppresenter.utils.webview import PlaywrightConverter, convert_html_to_pptx


@pytest.mark.skipif(
    not os.getenv("DEEPPRESENTER_CHROMIUM"), reason="requires the host image browser"
)
@pytest.mark.asyncio
@pytest.mark.parametrize("offline", [False, True])
async def test_container_export(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, offline: bool
) -> None:
    monkeypatch.chdir(tmp_path)
    source = tmp_path / "slide.html"
    source.write_text(
        '<html><body style="width:1280px;height:720px;margin:0">'
        "<h1>Export 263</h1>"
        '<script>document.querySelector("h1").textContent += '
        '(navigator.onLine ? " ONLINE" : " OFFLINE");</script></body></html>'
    )
    expected = "Export 263 OFFLINE" if offline else "Export 263 ONLINE"
    pdf = tmp_path / "preview.pdf"
    try:
        async with PlaywrightConverter(offline=offline) as converter:
            await converter.convert_to_pdf([source], pdf, "16:9")
        assert expected in PdfReader(pdf).pages[0].extract_text()
        assert any(image.stat().st_size for image in tmp_path.rglob("*.jpg"))
    finally:
        await PlaywrightConverter.shutdown()
    await convert_html_to_pptx(source, "out.pptx", offline=offline)
    with ZipFile("out.pptx") as deck:
        assert expected.encode() in deck.read("ppt/slides/slide1.xml")
